import json
import sys

def deduplicate_plane(file_path):
    print(f"Cleaning {file_path}...")
    try:
        with open(file_path, 'r') as f:
            data = json.load(f)
            
        entries = data.get('entries', [])
        unique_content = set()
        cleaned_entries = []
        
        for entry in entries:
            content = entry.get('content')
            if content not in unique_content:
                unique_content.add(content)
                cleaned_entries.append(entry)
            else:
                print(f"Removing duplicate: {content}")
                
        data['entries'] = cleaned_entries
        
        with open(file_path, 'w') as f:
            json.dump(data, f, indent=2)
            
        print(f"Done. Removed {len(entries) - len(cleaned_entries)} duplicates.")
        
    except FileNotFoundError:
        print(f"File not found: {file_path}")
    except Exception as e:
        print(f"Error: {e}")

if __name__ == "__main__":
    target_file = "_storage/web_demo/main/rule.json"
    deduplicate_plane(target_file)
