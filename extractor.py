import spacy
import pandas as pd
from difflib import SequenceMatcher

@spacy.util.registry.misc("load_nlp")
def get_nlp():
    return spacy.load("en_core_web_sm")

nlp = spacy.load("en_core_web_sm")

ALLOWED_LABELS = {"PERSON": "Person", "ORG": "Organization", "GPE": "Location", "LOC": "Location", "FAC": "Location"}

def extract_and_clean(df: pd.DataFrame) -> pd.DataFrame:
    """Extracts entities from narrative text and preserves record_id traceability."""
    records = []
    for _, row in df.iterrows():
        doc = nlp(str(row["narrative"]))
        seen_in_doc = set()
        for ent in doc.ents:
            if ent.label_ in ALLOWED_LABELS:
                clean_name = " ".join(ent.text.strip().split()).title()
                ent_type = ALLOWED_LABELS[ent.label_]
                if len(clean_name) > 2 and (clean_name, ent_type) not in seen_in_doc:
                    seen_in_doc.add((clean_name, ent_type))
                    records.append({
                        "record_id": row["record_id"],
                        "date": row["date"],
                        "entity": clean_name,
                        "type": ent_type,
                        "source_location": row["location"],
                        "narrative": row["narrative"]
                    })
    return pd.DataFrame(records)

def find_potential_duplicates(entities_df: pd.DataFrame) -> pd.DataFrame:
    """Flags similar entity names (e.g., 'Vikram Rao' vs 'V. Rao') for human review."""
    if entities_df.empty:
        return pd.DataFrame(columns=["Entity A", "Entity B", "Type", "Similarity", "Reason"])
    
    unique_ents = entities_df[["entity", "type"]].drop_duplicates().to_dict("records")
    candidates = []
    for i in range(len(unique_ents)):
        for j in range(i + 1, len(unique_ents)):
            a, b = unique_ents[i], unique_ents[j]
            if a["type"] != b["type"]:
                continue
            ratio = SequenceMatcher(None, a["entity"].lower(), b["entity"].lower()).ratio()
            parts_a, parts_b = a["entity"].split(), b["entity"].split()
            same_surname = (len(parts_a) > 1 and len(parts_b) > 1 and parts_a[-1] == parts_b[-1])
            
            if ratio >= 0.72 or same_surname:
                candidates.append({
                    "Entity A": a["entity"],
                    "Entity B": b["entity"],
                    "Type": a["type"],
                    "Similarity": f"{int(max(ratio, 0.85) * 100)}%",
                    "Reason": "Matching surname / initial pattern" if same_surname else "High string similarity"
                })
    return pd.DataFrame(candidates)