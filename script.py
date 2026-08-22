# Demonstration: Writing step-by-step to a text file in Python

# 1. Define the output file name
file_name = "output.txt"

# 2. Sample data to write line by line
steps_data = [
    "Step 1: Open the file using 'with open()'",
    "Step 2: Write line 1",
    "Step 3: Write line 2",
    "Step 4: File automatically closes when exiting the with block"
]

print(f"Creating and writing to '{file_name}'...\n")

# 3. Open file in write mode ('w') and write lines step by step
with open(file_name, "w") as file:
    for item in steps_data:
        file.write(item + "\n")
        print(f"Written: {item}")

print(f"\nDone! Check '{file_name}' in your workspace directory.")
