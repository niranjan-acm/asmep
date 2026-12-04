# ADR 0002: shared package is named `kernel`, not `platform`
Status: accepted. A top-level package named `platform` shadows Python's stdlib `platform` module and
breaks imports in third-party libraries. Never rename it back.
