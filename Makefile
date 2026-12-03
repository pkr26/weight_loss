.PHONY: foundation-check generate plan-check release-evidence

foundation-check:
	/usr/bin/python3 -I -B scripts/check_foundation.py

generate:
	/usr/bin/python3 -I -B scripts/generate_native_project.py

plan-check:
	/usr/bin/python3 -I -B scripts/validate_plan.py

release-evidence:
	/usr/bin/python3 -I -B scripts/report_release_evidence.py
