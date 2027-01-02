; The code knowledge base's own (tree-sitter-bash ships no tags.scm). Captures: @definition.function with its
; @name, @reference.call (a command) with its @name.

(function_definition name: (word) @name) @definition.function

(command name: (command_name (word) @name)) @reference.call
