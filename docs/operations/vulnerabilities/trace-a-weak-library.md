# Trace a weak library

Use this page when a new critical weakness of a library is announced. The answer must be there **within 4 hours**.

1. **Which versions of the app hold it?** Run
   `python3 -B config/scripts/find_library.py NAME` or, for one version of the library, `… NAME VERSION`.
   It searches the parts list (SBOM) beside every published version and names each one that holds the library. A line
   `NOT SEARCHED` means the answer is not complete: look at that version by hand.
2. **Is our code hit?** Read the advisory: is the weak function used, and can it be reached from the internet?
   The engine listens only inside the phone. Write the answer down, also when it is "no".
3. **Not hit:** add a `not_affected` statement to `vex` in `docs/security/supply-chain.json` with the reason.
4. **Hit:** open a private advisory on GitHub, repair within the times of `SECURITY.md`, publish a new version, and
   name the affected versions in the advisory.
5. **Afterwards:** keep a note in `docs/operations/incidents/` (form: `incident-note.md`) with the times of steps 1 to 4.

The daily check `release-watch` looks at the last three published versions by itself. This page is for all of them.
