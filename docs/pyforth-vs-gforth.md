# PyForth compared with Gforth and Standard Forth

PyForth is a small Forth-like interpreter written in Python. It borrows the
interactive, stack-based style of Forth, but it is not an ANS Forth or
Forth-2012 implementation and is not a drop-in replacement for Gforth.
Examples that use only familiar words such as `DUP`, `SWAP`, `+`, `:` and `;`
may look portable, but the details below matter when moving a program between
systems.

## What “Standard Forth” means

Standard Forth refers to a language specification, not one particular
interpreter. The standard groups words into word sets. Some word sets are
optional, and implementations document certain environmental choices. A
program that uses only the required words and follows their specified
semantics has a better chance of running on multiple systems; using an
optional word set or implementation extension narrows that portability.

Gforth is a full Forth system that aims to conform to ANS Forth and Forth-2012
and provides many optional word sets and its own extensions. Its behavior is
therefore much closer to the standards than PyForth's, though a Gforth program
can still rely on Gforth-specific features.

## Main differences

| Area | PyForth | Gforth and Standard Forth |
| --- | --- | --- |
| **Purpose** | A compact, approachable interpreter and Python extension experiment. | Gforth is a production Forth system; Standard Forth defines portable language behavior and word sets. |
| **Data stack values** | Holds Python objects directly: integers, floats, Booleans, strings, lists, dictionaries and other objects. | Standard Forth models cells, addresses and values according to the system's documented cell and memory model. Floating point and other values use their specified word sets and representations. |
| **Numbers and flags** | `/` performs ordinary division, so `7 2 /` gives `3.5`; `//` performs floor division. Comparisons leave Python `True` or `False`. | Standard integer division and flag semantics follow the standard. A true flag is conventionally all bits set (`-1` in common systems), not Python `True` (which behaves numerically like `1`). Gforth follows those Forth conventions. |
| **Names** | Word names are case-insensitive and stored in lowercase. | Standard Forth systems are case-insensitive by default, with system options able to affect this; Gforth is case-insensitive by default. |
| **Memory and defining words** | Variables and values are convenient Python-backed storage. The language does not expose the full standard data-space and address model. | Standard Forth includes a defined memory model and words for addresses, dictionary allocation and defining behavior. Gforth implements these and offers additional facilities. |
| **Compilation** | Colon definitions are parsed and stored as interpreter operations. PyForth has immediate words and compiler callbacks, but does not implement the complete standard compilation model. | Standard Forth specifies interpretation and compilation semantics, execution tokens and defining words. Gforth supports these semantics and additional compiler tools. |
| **Locals and loops** | Supports PyForth locals such as `{: x y :}`, plus `FOR ... ENDFOR`, `BREAK` and `CONTINUE`. | Standard Forth has its own required and optional control-flow facilities. Gforth also provides locals and extensions, but syntax and availability should be checked against the target system. |
| **Strings and collections** | Strings are Python strings; lists and dictionaries can be manipulated directly on the data stack. | Standard Forth strings are generally represented by an address and length, and general-purpose collections are not built into the core language. Gforth provides standard string words and extra libraries. |
| **Host integration** | Python blocks and a Python embedding API are central features. PFSH adds shell routing, pipelines and job control on POSIX systems. | Gforth integrates with its host environment and supports extensions, but PyForth's Python blocks, embedding API and PFSH are PyForth-specific. |

## Small examples that differ

### Division and true flags

```forth
7 2 / . cr
true 1 + . cr
```

In PyForth these print `3.5` and `2`. The first uses Python-style ordinary
division, and `TRUE` is a Python Boolean. For a traditional Forth integer
quotient, use the integer-division word supported by the target system. When
porting code that does arithmetic on flags, explicitly convert a PyForth flag
with `NEGATE` if the target expects the common all-bits-set true value:

```forth
: zero-mask 0= negate ;
0 zero-mask . cr
```

This prints `-1` in PyForth. Avoid assuming that every Forth implementation
represents true identically unless the standard word's flag semantics are all
you need.

### Locals and Python values

```forth
: distance {: x y :} x x * y y * + sqrt ;
3 4 distance . cr
```

This PyForth example uses named locals and produces `5.0`. PyForth can also
place a Python list on the stack and pass it to Python-backed words. That
convenience is outside the portable Forth data model. Use the target system's
documented locals and memory facilities when portability matters.

## Porting guidance

- Start with the standard word reference for the target system, then check
  whether each word belongs to a required or optional word set.
- Treat PyForth conveniences such as `//`, Python Boolean results, direct
  Python objects, `{: ... :}`, `FOR ... ENDFOR`, Python blocks and PFSH
  commands as non-portable unless you provide an implementation for the
  destination.
- Check stack effects, numeric behavior, string representation, memory
  assumptions and compiler behavior. Similar spelling does not guarantee
  identical semantics.
- For code intended to run on Gforth and other Forth systems, test it on each
  target. Gforth's extensions are useful, but they are not automatically
  portable just because Gforth also supports Standard Forth.

For PyForth's complete word list and examples, see the [PyForth guide and
reference](pyforth-reference.md). For Gforth's conformance and extension
notes, see the [Gforth standard conformance chapter](https://gforth.org/manual/Standard-conformance.html)
and [standard versus extensions](https://gforth.org/manual/1.0/Standard-vs-Extensions.html).
The [Forth Standard site](https://forth-standard.org/) links to the standard
and organizes its words by word set.
