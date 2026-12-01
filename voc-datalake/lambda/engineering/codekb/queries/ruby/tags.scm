; Adapted from tree-sitter-ruby's queries/tags.scm (MIT); see codekb/queries/NOTICE.
; Captures: @definition.<kind> with its @name, @reference.call with its @name.

(method name: (_) @name) @definition.method

(singleton_method name: (_) @name) @definition.method

(class name: [(constant) (scope_resolution name: (_))] @name) @definition.class

(singleton_class value: [(constant) (scope_resolution name: (_))] @name) @definition.class

(module name: [(constant) (scope_resolution name: (_))] @name) @definition.module

(call method: (identifier) @name) @reference.call
