; Adapted from tree-sitter-php's queries/tags.scm (MIT); see
; codekb/queries/NOTICE. Captures: @definition.<kind> with its @name, @reference.call with its @name.

(namespace_definition name: (namespace_name) @name) @definition.module

(interface_declaration name: (name) @name) @definition.interface

(trait_declaration name: (name) @name) @definition.trait

(class_declaration name: (name) @name) @definition.class

(enum_declaration name: (name) @name) @definition.enum

(function_definition name: (name) @name) @definition.function

(method_declaration name: (name) @name) @definition.method

(function_call_expression
  function: [(name) (qualified_name (name))] @name) @reference.call

(scoped_call_expression name: (name) @name) @reference.call

(member_call_expression name: (name) @name) @reference.call

(object_creation_expression [(name) (qualified_name (name))] @name) @reference.call
