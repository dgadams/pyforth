# Changelog

## 0.14.0

- Add `for ... endfor` to iterate over Python iterables with `i`, `j` and `leave`.
- Add list and dictionary operations for editing, lookup, conversion and iteration.
- Update the README and rebuild the cheat sheet and word index.


## 0.13.0

### Breaking changes

- Remove extra stack words: `2swap`, `2over`, `2rot`, `2nip`, `2tuck`, `-rot`,
  `pick`, `roll`, `2>r`, `2r>`, `2r@`, `rdepth` and `2constant`.
- Remove cell memory words: `create`, `does>`, `allot`, `,`, `here`, `cell`,
  `cells`, `cell+`, `align`, `aligned`, `2!`, `2@`, `2variable`, `fill`,
  `erase`, `move`, `dump`, `bounds`, `on` and `off`.
- Remove pictured output words: `<#`, `#`, `#s`, `#>`, `hold` and `sign`.
- Remove number conversion words: `>number`, `s>number?`, `environment?`, `u.`
  and `u.r`.
- Remove address-style string words: `compare`, `search`, `/string`,
  `-leading` and `-trailing`.
- `@`, `!` and `+!` work only with variables.
- `array` in `stdlib.fs` now defines a zero-filled list. Use `get` and `set` to
  read and change items.
- Remove `counter` from `stdlib.fs`.

### Other changes

- Update the tests, examples, README and cheat sheet to match.

## 0.12.0

### Breaking changes

- All string forms take Python-style escapes, including `"text"`, `s"`, `."`,
  `abort"` and `.(`. Write `\\` for a literal backslash, as in Windows paths.
- Remove `s\"` and `.\"`, which are no longer needed.
- Unknown escapes such as `\d` are kept as written instead of raising an error.

### Other changes

- Group `pyforth.py` into sections marked by comment banners.

## 0.11.1

- Add `endif` as an alias for `then`.
- Add escaped string literals with Python-style escape sequences.
- Add `mono-ms` for elapsed timing and `epoch` for Unix time in milliseconds.
- Add path, file and directory checks, and string prefix and suffix helpers.
- Expand the cheat sheet with a title page, a four-page primer, linked contents, and an alphabetical word index.
- Expand tests and document the new words and their behavior.

## 0.5.0

- Earlier recorded release of PyForth.
