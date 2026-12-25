; Adapted from tree-sitter-python's queries/tags.scm (MIT); see
; codekb/queries/NOTICE. Captures: @definition.<kind> with its @name, @reference.call with its @name.

(module (expression_statement (assignment left: (identifier) @name) @definition.constant))

(class_definition
  name: (identifier) @name) @definition.class

(function_definition
  name: (identifier) @name) @definition.function

(call
  function: [
      (identifier) @name
      (attribute
        attribute: (identifier) @name)
  ]) @reference.call
