; The code knowledge base's own: @import is a sourced file's path as written (recorded, not resolved: tier 2).

(command
  name: (command_name (word) @_source)
  argument: [(word) (string) (raw_string)] @import
  (#any-of? @_source "source" "."))
