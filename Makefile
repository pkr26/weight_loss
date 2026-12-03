.PHONY: foundation-check generate

foundation-check:
	/usr/bin/python3 -I -B scripts/check_foundation.py

generate:
	/usr/bin/python3 -I -B scripts/generate_native_project.py
