# skills.md — UC-X Ask My Documents

skills:
  - name: retrieve_documents
    description: >
      Loads all 3 policy files (HR leave, IT acceptable use, Finance reimbursement),
      parses each into numbered sections, and builds an index keyed by document
      name and section number for fast lookup.
    input: >
      A directory path (string) pointing to the folder containing the 3 policy
      .txt files.
    output: >
      A dictionary mapping document_name -> section_number -> section_content.
      Also prints a summary of how many sections were loaded from each document.
    error_handling: >
      If any file is missing, print a warning and continue with available files.
      If a file cannot be parsed, include its raw content with a warning.

  - name: answer_question
    description: >
      Takes a question string and the indexed documents, searches for relevant
      sections using keyword matching, and returns a single-source answer with
      citation OR the refusal template.
    input: >
      A question (string) and the document index (dict from retrieve_documents).
    output: >
      A formatted answer string containing: the answer text, the source document
      name, the section number cited, and the exact text from the source.
      OR the refusal template if the question is not covered.
    error_handling: >
      If the question matches content from multiple documents, answer from the
      single most relevant document only. If genuinely ambiguous across documents,
      refuse and explain that blending would be required.
