; Adapted from tree-sitter-swift's queries/tags.scm (MIT); see
; codekb/queries/NOTICE. Captures: @definition.<kind> with its @name, @reference.call with its @name. A struct, an
; enum and a class are all class_declaration here: the indexer tells them by their keyword.

(class_declaration name: (type_identifier) @name) @definition.class

(protocol_declaration name: (type_identifier) @name) @definition.interface

(function_declaration name: (simple_identifier) @name) @definition.function

(protocol_function_declaration name: (simple_identifier) @name) @definition.method

(call_expression . (simple_identifier) @name) @reference.call

(call_expression
  . (navigation_expression suffix: (navigation_suffix suffix: (simple_identifier) @name))) @reference.call
