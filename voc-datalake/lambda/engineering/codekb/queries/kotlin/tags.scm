; The code knowledge base's own (tree-sitter-kotlin ships no tags.scm). Captures: @definition.<kind> with its @name,
; @reference.call with its @name. An interface is a class_declaration here: the indexer tells it by its keyword.

(class_declaration
  name: (identifier) @name) @definition.class

(object_declaration
  name: (identifier) @name) @definition.class

(function_declaration
  name: (identifier) @name) @definition.function

(call_expression
  . (identifier) @name) @reference.call

(call_expression
  . (navigation_expression (identifier) @name .)) @reference.call
