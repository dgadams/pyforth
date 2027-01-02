\ Run from the repository root with: python3 pyforth.py --script examples/py-tools-demo.fs
"examples/py-tools.fs" require

"7" py-json-parse . cr
42 py-json-format type cr
[] "red" append "blue" append "red" append py-counter . cr
[] 4 append 6 append 8 append py-mean . cr
[] 4 append 6 append 8 append py-median . cr
"examples/py-tools.fs" py-path-name type cr
"examples/py-tools.fs" py-path-suffix type cr
"examples/py-tools.fs" py-path-exists? . cr
