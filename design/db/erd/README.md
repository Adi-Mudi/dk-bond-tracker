# ERD level map

One DrawDB file per model level, built 1 -> 2 -> 3.

1. conceptual.json — entities and relationships (the business view); conceptual.svg exported from it
2. logical.json — tables, columns, keys, foreign keys; logical.svg exported from it
3. physical.json — engine types, constraints, indexes; physical.svg exported from it; physical.sql is the DrawDB SQL export for checking only, never run as a migration

Map: entity -> logical table -> physical table, one version of the truth across the three files.
