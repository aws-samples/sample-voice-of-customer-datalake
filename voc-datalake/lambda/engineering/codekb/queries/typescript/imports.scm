; The code knowledge base's own: @import is the module specifier (a string, quotes kept: the indexer strips them),
; @import.name a name taken from it.

(import_statement
  (import_clause
    (named_imports (import_specifier name: (identifier) @import.name)))
  source: (string) @import)

(import_statement
  (import_clause (identifier) @import.name)
  source: (string) @import)

(import_statement
  source: (string) @import)

(export_statement
  source: (string) @import)

(call_expression
  function: (identifier) @_require
  arguments: (arguments . (string) @import)
  (#eq? @_require "require"))
