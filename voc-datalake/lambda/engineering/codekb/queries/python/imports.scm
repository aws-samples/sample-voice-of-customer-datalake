; The code knowledge base's own: @import is the module as written, @import.name a name taken from it.

(import_statement
  name: [
    (dotted_name) @import
    (aliased_import name: (dotted_name) @import)
  ])

(import_from_statement
  module_name: [(dotted_name) (relative_import)] @import
  name: [
    (dotted_name) @import.name
    (aliased_import name: (dotted_name) @import.name)
  ])

(import_from_statement
  module_name: [(dotted_name) (relative_import)] @import
  (wildcard_import))
