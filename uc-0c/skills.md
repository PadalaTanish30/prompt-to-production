# skills.md — UC-0C Number That Looks Right

skills:
  - name: load_dataset
    description: >
      Reads the ward_budget.csv file, validates that required columns exist,
      and reports null counts and which specific rows have null actual_spend
      values before returning the data.
    input: >
      A file path (string) pointing to the ward_budget.csv file.
    output: >
      A list of dictionaries representing the CSV rows, plus a printed report
      of null values found (count, which ward/category/period, and the reason
      from the notes column).
    error_handling: >
      If the file does not exist or required columns are missing, print a
      clear error message and exit. If unexpected data types are found,
      warn but continue.

  - name: compute_growth
    description: >
      Takes a ward name, category name, and growth type (MoM or YoY), filters
      the dataset, and computes growth rates per period. Shows the formula
      alongside each result. Flags null values.
    input: >
      ward (string), category (string), growth_type (string: "MoM" or "YoY"),
      and the loaded dataset (list of dicts).
    output: >
      A list of dicts with keys: period, actual_spend, previous_spend,
      formula, growth_rate, flag. Written to a CSV file.
    error_handling: >
      If ward or category not found in dataset, print error and exit.
      If growth_type is not "MoM" or "YoY", refuse and ask user to specify.
      If a period has null actual_spend, set growth_rate to "N/A" and flag
      with the reason from the notes column.
