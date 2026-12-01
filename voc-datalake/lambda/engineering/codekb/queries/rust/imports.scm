; The code knowledge base's own: @import is a use path as written; @import.mod a module declared in its own file
; (`mod x;`: the indexer keeps only a mod_item without a body).

(use_declaration argument: (_) @import)

(mod_item name: (identifier) @import.mod) @import.mod_item
