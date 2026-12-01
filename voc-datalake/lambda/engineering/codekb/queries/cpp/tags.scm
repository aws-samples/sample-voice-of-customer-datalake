; Adapted from tree-sitter-cpp's queries/tags.scm (MIT); see
; codekb/queries/NOTICE. Captures: @definition.<kind> with its @name, @reference.call with its @name.

(struct_specifier name: (type_identifier) @name body: (_)) @definition.struct

(union_specifier name: (type_identifier) @name body: (_)) @definition.struct

(enum_specifier name: (type_identifier) @name body: (_)) @definition.enum

(class_specifier name: (type_identifier) @name body: (_)) @definition.class

(namespace_definition name: (namespace_identifier) @name) @definition.module

(function_definition
  declarator: (function_declarator
    declarator: [
      (identifier) @name
      (field_identifier) @name
      (qualified_identifier name: (identifier) @name)
    ])) @definition.function

(function_definition
  declarator: (reference_declarator (function_declarator declarator: (identifier) @name))) @definition.function

(function_definition
  declarator: (pointer_declarator (function_declarator declarator: (identifier) @name))) @definition.function

(type_definition declarator: (type_identifier) @name) @definition.type

(call_expression
  function: [
    (identifier) @name
    (field_expression field: (field_identifier) @name)
    (qualified_identifier name: (identifier) @name)
  ]) @reference.call
