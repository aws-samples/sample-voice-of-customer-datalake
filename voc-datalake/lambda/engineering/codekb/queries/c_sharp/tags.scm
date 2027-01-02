; The code knowledge base's own (tree-sitter-c-sharp ships no tags.scm). Captures: @definition.<kind> with its
; @name, @reference.call with its @name.

(class_declaration name: (identifier) @name) @definition.class

(record_declaration name: (identifier) @name) @definition.class

(interface_declaration name: (identifier) @name) @definition.interface

(struct_declaration name: (identifier) @name) @definition.struct

(enum_declaration name: (identifier) @name) @definition.enum

(method_declaration name: (identifier) @name) @definition.method

(constructor_declaration name: (identifier) @name) @definition.method

(namespace_declaration name: (_) @name) @definition.module

(invocation_expression
  function: [
    (identifier) @name
    (member_access_expression name: (identifier) @name)
  ]) @reference.call

(object_creation_expression type: (identifier) @name) @reference.call
