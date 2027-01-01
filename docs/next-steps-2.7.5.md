# Suggested next steps for 2.7.5

These follow the 2.7.4 organization and usability work.

1. Add focused coverage for saved Python source validation, including scope
   boundaries, built-in shadowing and indirect access to interpreter state.
2. Continue splitting PFSH pipeline orchestration at its existing seams while
   keeping `pfsh.py` as one file and preserving its public behavior.
3. Review platform-specific shell behavior on native Windows and POSIX systems,
   especially command fallback, quoting and process cleanup.
4. Improve diagnostics for rejected saved-library code so each rejection names
   the unsafe construct and points to its source location.
5. Keep the reference examples synchronized with routing and startup behavior;
   rebuild the PDF and portable archive for each release.
