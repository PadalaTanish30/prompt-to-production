# skills.md — UC-0A Complaint Classifier

skills:
  - name: classify_complaint
    description: >
      Takes a single complaint row (as a dictionary) and returns a classification
      result with category, priority, reason, and flag fields.
    input: >
      A Python dictionary representing one CSV row with keys: complaint_id,
      date_raised, city, ward, location, description, reported_by, days_open.
    output: >
      A Python dictionary with keys: complaint_id (copied from input), category
      (one of the 10 allowed values), priority (Urgent/Standard/Low), reason
      (one sentence citing words from description), flag (NEEDS_REVIEW or empty string).
    error_handling: >
      If the input dictionary is missing the 'description' key or the description
      is empty/null, return category='Other', priority='Low',
      reason='Invalid input row — missing or empty description', flag='NEEDS_REVIEW'.

  - name: batch_classify
    description: >
      Reads an entire CSV file of complaints, classifies each row using
      classify_complaint, and writes the results to an output CSV file.
    input: >
      Two strings: input_path (path to the input CSV file) and output_path
      (path where the results CSV should be written).
    output: >
      A CSV file written to output_path with columns: complaint_id, category,
      priority, reason, flag. One row per complaint, in the same order as input.
    error_handling: >
      If a row fails classification, log a warning and write a row with
      category='Other', priority='Low', reason='Classification failed',
      flag='NEEDS_REVIEW'. Never crash — always produce an output file even
      if some rows fail.
