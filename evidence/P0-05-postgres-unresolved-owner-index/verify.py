"""Look for recipe output declarations matching unresolved PostgreSQL owners."""

import argparse
import ast
from collections import Counter, defaultdict
from hashlib import sha256
import json
from pathlib import Path
import re
import sqlite3
import subprocess
import tarfile


RESOLVED_TOOL = "94509292c18a5a723587c3fdb730806c3dfe16479a5c033142a9bb5a07bc9490"
RECOVERED_REPORT = "58b68fe3f4483b30c6d465b554d44d195eccf30f0d2dd9cdeb49a81449aadcfd"
OWNER_FIELDS = ("id", "name", "version", "store_path", "deriver", "active_profile", "registered_nar_hash")


def require(condition, message):
    if not condition:
        raise ValueError(message)


def reviewed_reader(evidence):
    path = evidence / "P0-05-postgres-resolved-cache-sources" / "verify.py"
    code = path.read_bytes()
    require(sha256(code).hexdigest() == RESOLVED_TOOL, "Changed reviewed recipe-closure implementation")
    namespace = {"__name__": "p0_reviewed_reader", "__file__": str(path)}
    exec(compile(code, str(path), "exec"), namespace)
    return namespace


def unresolved_owners(owners, initial, recovered, recipes):
    require(owners.keys() == initial.keys() and len(owners) == 274 and len(recovered) == 38
            and recovered.keys() <= initial.keys(), "Reviewed owner inventories differ")
    result = {}
    paths = set()
    for identifier, owner in sorted(owners.items()):
        previous = initial[identifier]
        require(identifier == owner["id"] and all(previous[field] == owner[field] for field in OWNER_FIELDS),
                "Owner status differs from the locked image registry")
        if identifier in recovered:
            require(previous["state"] == "registered_deriver_absent" and owner["deriver"] in recipes
                    and all(recovered[identifier][field] == owner[field] for field in OWNER_FIELDS), "Recovered owner inventory differs")
            continue
        state = previous["state"]
        if state not in {"no_registered_deriver", "registered_deriver_absent"}:
            continue
        require(owner["deriver"] not in recipes and (owner["deriver"] is None) == (state == "no_registered_deriver")
                and owner["store_path"] not in paths, "Unresolved owner scope differs")
        paths.add(owner["store_path"])
        result[identifier] = {**{field: owner[field] for field in OWNER_FIELDS}, "registry_state": state}
    require(Counter(row["registry_state"] for row in result.values()) == {"no_registered_deriver": 144, "registered_deriver_absent": 34},
            "Unresolved owner inventory differs")
    return result


def output_term(recipe, raw, coord, reader):
    try:
        outputs, _, _, platform = coord["parse_recipe"](raw, reader)
        require(outputs and all(re.fullmatch(r"[A-Za-z0-9_+.-]{1,128}", name) and name not in {".", ".."}
                                and coord["STORE_PATH"].fullmatch(values[0]) for name, values in outputs.items()),
                "Unsupported declaration name or store output path")
        return outputs, platform, False
    except ValueError:
        require(recipe.endswith("-user-environment.drv"), "Unsupported recipe output term")
    term = ast.parse(raw.decode("utf-8"), mode="eval").body
    require(isinstance(term, ast.Call) and isinstance(term.func, ast.Name) and term.func.id == "Derive"
            and len(term.args) == 7 and not term.keywords, "Unsupported profile term")
    outputs, dependencies, sources, platform, builder, arguments, env = (ast.literal_eval(field) for field in term.args)
    require(platform == "builtin" and builder == "builtin:buildenv" and isinstance(outputs, list) and len(outputs) == 1
            and dependencies == [] and arguments == [] and reader["string_list"](sources) and len(sources) == 1
            and coord["STORE_PATH"].fullmatch(sources[0]),
            "Unexpected profile builder or output inventory")
    output = outputs[0]
    require(isinstance(output, tuple) and len(output) == 4 and reader["string_list"](list(output)), "Unexpected profile output term")
    name, path, algorithm, digest = output
    require(name == "out" and coord["STORE_PATH"].fullmatch(path) and algorithm == digest == "", "Invalid profile output declaration")
    require(isinstance(env, list) and all(isinstance(pair, tuple) and len(pair) == 2 and reader["string_list"](list(pair)) for pair in env),
            "Unexpected profile environment shape")
    attributes = reader["spec_pairs"](env)
    require(set(attributes) == {"allowSubstitutes", "builder", "derivations", "manifest", "name", "out", "preferLocalBuild", "system"}
            and attributes["builder"] == builder and attributes["system"] == platform and attributes["name"] == "user-environment"
            and attributes["manifest"] == sources[0] and attributes["out"] == path, "Profile environment disagrees with its term")
    selection = attributes["derivations"]
    entries = selection.split()
    require(attributes["allowSubstitutes"] == "" and attributes["preferLocalBuild"] == "1" and all(32 <= ord(char) <= 126 for char in selection)
            and len(entries) % 4 == 0 and all(entries[index:index + 3] == ["true", "5", "1"]
                                             and coord["STORE_PATH"].fullmatch(entries[index + 3])
                                             for index in range(0, len(entries), 4)), "Unsupported profile package selection")
    return {name: [path, algorithm, digest]}, platform, True


def match_outputs(recipes, targets, provenance, parse):
    matches = defaultdict(list)
    unsupported = []
    paths = Counter()
    profile_recipes = 0
    for recipe, raw in sorted(recipes.items()):
        digest = sha256(raw).hexdigest()
        try:
            outputs, platform, profile = parse(recipe, raw)
        except (ValueError, TypeError, SyntaxError, RecursionError):
            unsupported.append({"deriver": recipe, "sha256": digest, "evidence": provenance[recipe]})
            continue
        profile_recipes += profile
        for name, (path, algorithm, output_hash) in sorted(outputs.items()):
            paths[path] += 1
            if path in targets:
                matches[path].append({"deriver": recipe, "deriver_sha256": digest, "evidence": provenance[recipe],
                                      "platform": platform, "output": name, "declared_output_hash_algorithm": algorithm,
                                      "declared_output_hash": output_hash})
    return matches, unsupported, paths, profile_recipes


def collect(image, evidence):
    resolved = reviewed_reader(evidence)
    owner = resolved["owner_reader"](evidence)
    cache = owner["read_reviewed"](evidence / "P0-05-postgres-cached-recipes" / "verify.py", owner["CACHED_TOOL"])
    coord = cache["load_reviewed"](evidence / "P0-05-postgres-nix-source-coordinates" / "verify.py", cache["COORD_TOOL"])
    nar = coord["load_reviewed"](evidence / "P0-05-postgres-nar-content" / "verify.py", coord["NAR_TOOL"])
    reader = coord["load_reviewed"](evidence / "P0-05-postgres-server-source-notice" / "verify.py", coord["DERIVE_TOOL"])
    transport = cache["load_reviewed"](evidence / "P0-05-postgres-missing-derivations" / "discover.py", cache["DISCOVERY_TOOL"])
    closure = evidence / "P0-05-postgres-nix-closure"
    binding = nar["locked_json"](closure / "binding.json", nar["BINDING"])
    index = nar["locked_json"](closure / "store-index.json", nar["STORE_INDEX"])
    scanner = nar["locked_json"](evidence / "P0-05-supabase-image-license-inventory" / "postgres-package-licenses.json", coord["SCANNER"])
    registry, original, image_paths = coord["read_image"](image, binding, nar)
    owners = coord["owner_rows"](scanner, index, registry)
    owner_files, cached_owners = owner["recovered_recipes"](evidence, cache, coord, nar, reader)
    combined = owner["checked_union"](registry, original, owner_files, image_paths)
    recovered = owner["recovered_owners"](owners, cached_owners)
    prerequisites = resolved["authenticated_dependencies"](evidence, cache, coord, nar, reader)
    partial = nar["locked_json"](evidence / "P0-05-postgres-cached-source-coordinates" / "verification.json", "9e8ded0328acdb3b4dfbea22a4987c6139ae0d55308c9f67b676c8e5df444a1a")
    recipes = resolved["extend_direct_closure"](combined, prerequisites, partial["owners"], image_paths, registry)
    corpus = dict.fromkeys(original, "locked_image") | dict.fromkeys(owner_files, "cached_owner") | dict.fromkeys(prerequisites, "cached_direct_dependency")
    recovered_scope = nar["locked_json"](evidence / "P0-05-postgres-resolved-cache-sources" / "verification.json", RECOVERED_REPORT)
    require(recovered.keys() == recovered_scope["owners"].keys() and len(recipes) == len(corpus) == 5924,
            "Recipe output observation corpus differs")
    initial = transport["coordinates"](evidence)
    unresolved = unresolved_owners(owners, initial["owners"], recovered_scope["owners"], recipes)
    targets = {row["store_path"] for row in unresolved.values()}
    candidates, unsupported, declared_paths, profiles = match_outputs(recipes, targets, corpus,
                                                                       lambda recipe, raw: output_term(recipe, raw, coord, reader))
    for row in unresolved.values():
        declarations = candidates.get(row["store_path"], [])
        row["observed_outputs"] = declarations
        row["state"] = "no_matching_output_observed" if not declarations else (
            "one_matching_output_observed" if len(declarations) == 1 else "multiple_matching_outputs_observed")
    return {"image_sha256": nar["ARCHIVE_HASH"], "initial_report_sha256": transport["COORDINATES"],
            "recovered_report_sha256": RECOVERED_REPORT, "recipe_count": len(recipes), "parsed_recipe_count": len(recipes) - len(unsupported),
            "profile_output_recipe_count": profiles, "declared_output_count": sum(declared_paths.values()),
            "distinct_declared_output_paths": len(declared_paths), "paths_with_multiple_declarations": sum(count > 1 for count in declared_paths.values()),
            "unreadable_recipes": unsupported, "unresolved_owner_count": len(unresolved),
            "registry_states": dict(Counter(row["registry_state"] for row in unresolved.values())),
            "observed_states": {state: dict(Counter(row["state"] for row in unresolved.values() if row["registry_state"] == state))
                                for state in ("no_registered_deriver", "registered_deriver_absent")}, "owners": unresolved}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--image", required=True, type=Path)
    args = parser.parse_args()
    try:
        print(json.dumps(collect(args.image, Path(__file__).resolve().parents[1]), indent=2, sort_keys=True, allow_nan=False))
    except (OSError, EOFError, ValueError, KeyError, TypeError, sqlite3.Error, tarfile.TarError, subprocess.TimeoutExpired) as error:
        parser.exit(1, f"{error}\n")


if __name__ == "__main__":
    main()
