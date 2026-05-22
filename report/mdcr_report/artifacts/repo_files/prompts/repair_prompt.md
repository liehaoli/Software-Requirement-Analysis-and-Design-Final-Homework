# Structured Output Repair

Repair the raw model output so it validates against the requested schema.

Return only JSON. Do not add new findings unless they are directly supported by the raw output or prior structured models. Remove extra fields, map only obvious aliases, and use ASCII punctuation only.

## Schema Name

{{schema_name}}

## Validation Errors

{{validation_errors_json}}

## Raw Output

{{raw_output_text}}
