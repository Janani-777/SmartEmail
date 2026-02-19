import pandas as pd
import re

# Load dataset
df = pd.read_csv("emails_dataset.csv")

print("Original Shape:", df.shape)

# -----------------------------
# 1. Remove completely empty rows
# -----------------------------
df.dropna(how="all", inplace=True)

# -----------------------------
# 2. Remove rows with missing labels
# -----------------------------
df = df[df["label"].notna()]

# -----------------------------
# 3. Combine subject + text
# -----------------------------
df["email_text"] = df["subject"].astype(str) + " " + df["text"].astype(str)
df["label"] = df["label"].str.strip().str.capitalize()
# -----------------------------
# 4. Clean text professionally
# -----------------------------
def clean_text(text):
    text = re.sub(r"\[FROM_.*?\]", "", text)   # remove [FROM_xxx]
    text = re.sub(r"SUBJECT:", "", text)
    text = re.sub(r"BODY:", "", text)
    text = re.sub(r"http\S+", "", text)       # remove URLs
    text = re.sub(r"[^a-zA-Z ]", " ", text)   # keep only letters
    text = text.lower()
    text = re.sub(r"\s+", " ", text).strip()
    return text

df["email_text"] = df["email_text"].apply(clean_text)

# -----------------------------
# 5. Remove duplicates
# -----------------------------
df.drop_duplicates(subset="email_text", inplace=True)

print("Cleaned Shape:", df.shape)

# -----------------------------
# 6. Keep only required columns
# -----------------------------
df_final = df[["email_text", "label"]]

# Save cleaned dataset
# Standardize labels


df_final.to_csv("cleaned_emails_dataset.csv", index=False)
print(df_final["label"].value_counts())


print("Cleaning Completed Successfully ✅")
