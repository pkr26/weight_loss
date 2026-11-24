# Preparation resources

These resources support P0 review and synthetic implementation planning. They are not loaded by an application, signed clinical policies, validated models or a published educational library.

- [Clinical availability resource](Clinical/availability.preparation.v1.json) records explicit unavailable gates and preserves stopping an existing fast. It contains no numeric clinical rule or formula.
- [Clinical review dossiers](Clinical/review-dossiers.preparation.v1.json) prepare O002, O003, O004 and O015 review. All approval and reviewer fields are empty intentionally.
- [Approval evidence template](Clinical/approval-evidence.template.v1.json) lists evidence a future qualified reviewer must supply. Completing a template alone is insufficient; the signed source artifacts and independent review must exist.
- [Original content inventory](Content/inventory.preparation.v1.json) proposes twelve original outlines across articles, audio and video. Final authors, sources, rights, media, transcripts and qualified review remain required.
- [Production checklist](Content/production-checklist.md) defines commissioning, review, accessibility, publication and retirement responsibilities.
- [Preparation tests](Review/test_preparation.py) check the resource structure and absence of invented approval. They do not establish runtime, native, clinical or legal behavior.

Run `python3 -m unittest discover -s Resources/Review -p 'test_*.py' -v` from the repository root. Root's P0 phase gate also requires the applicable code mutation result strictly above 95% and all mandatory package evidence. Passing resource tests cannot advance a phase on its own.
