; The code knowledge base's own: @import is a require's path as written (recorded, not resolved: tier 2).

(call
  method: (identifier) @_require
  arguments: (argument_list . (string) @import)
  (#any-of? @_require "require" "require_relative" "load"))
