"""
Verify that both api.py and extract_taxonomy.py use identical prompts.
"""
import sys
sys.path.insert(0, '.')

# Import from both files
from api import build_taxonomy_prompt as api_prompt
from extract_taxonomy import build_taxonomy_prompt as extract_prompt

print("=" * 80)
print("PROMPT COMPARISON TEST")
print("=" * 80)

api_result = api_prompt()
extract_result = extract_prompt()

print(f"\nAPI Prompt Length: {len(api_result)} characters")
print(f"Extract Prompt Length: {len(extract_result)} characters")

if api_result == extract_result:
    print("\n✅ PROMPTS ARE IDENTICAL!")
else:
    print("\n❌ PROMPTS ARE DIFFERENT!")
    print("\nShowing last 500 characters of each:")
    print("\n--- API.PY ---")
    print(api_result[-500:])
    print("\n--- EXTRACT_TAXONOMY.PY ---")
    print(extract_result[-500:])

print("\n" + "=" * 80)

