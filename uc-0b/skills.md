# skills.md — UC-0B Summary That Changes Meaning

skills:
  - name: retrieve_policy
    description: >
      Loads a .txt policy file and parses it into structured numbered sections,
      preserving the original section headings and clause numbers.
    input: >
      A file path (string) pointing to a .txt policy document.
    output: >
      A list of dictionaries, each with keys: section_number (e.g. "2.3"),
      section_heading (e.g. "ANNUAL LEAVE"), and content (the full text of
      that clause).
    error_handling: >
      If the file does not exist or cannot be read, print a clear error message
      and exit. If a section cannot be parsed, include it as raw text with a
      warning flag.

  - name: summarize_policy
    description: >
      Takes structured policy sections and produces a compliant clause-by-clause
      summary that preserves all obligations, conditions, and binding verbs.
    input: >
      A list of structured sections (as produced by retrieve_policy).
    output: >
      A plain-text summary string with section headings and clause references.
      Every numbered clause is represented. Multi-condition obligations preserve
      ALL conditions. No information is added beyond what's in the source.
    error_handling: >
      If a clause cannot be summarised without meaning loss, quote it verbatim
      and flag with [VERBATIM — meaning loss risk]. Never silently drop a clause.
