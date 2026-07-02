import re

def clean_html(text):
    """Removes HTML tags from the text."""
    clean = re.compile('<.*?>')
    return re.sub(clean, '', text)

def shorten_urls(text):
    """Finds URLs and shortens them to domain.com/... to save tokens."""
    url_pattern = r'https?://(www\.)?([a-zA-Z0-9-]+)(\.[a-zA-Z0-9-]+)+(/[a-zA-Z0-9-._~:/?#\[\]@!$&\'()*+,;=]*)?'
    
    def replace_url(match):
        domain = match.group(2) + (match.group(3) if match.group(3) else "")
        return f"{domain}/..."
        
    return re.sub(url_pattern, replace_url, text)

def deduplicate_lines(text):
    """Detects consecutive duplicate lines (common in logs/errors) and collapses them."""
    lines = text.split('\n')
    if not lines:
        return text
        
    compressed_lines = []
    prev_line = None
    repeat_count = 0
    
    for line in lines:
        cleaned_line = line.strip()
        if not cleaned_line:
            # Skip consecutive blank lines
            if prev_line == "":
                continue
            prev_line = ""
            compressed_lines.append("")
            continue
            
        if cleaned_line == prev_line:
            repeat_count += 1
        else:
            if repeat_count > 0:
                compressed_lines.append(f"  [повторюється ще {repeat_count} раз(ів)]")
                repeat_count = 0
            compressed_lines.append(line)
            prev_line = cleaned_line
            
    if repeat_count > 0:
        compressed_lines.append(f"  [повторюється ще {repeat_count} раз(ів)]")
        
    return '\n'.join(compressed_lines)

def compress_context(text):
    """Unified function to compress text context to save tokens."""
    if not text:
        return text
    text = clean_html(text)
    text = shorten_urls(text)
    text = deduplicate_lines(text)
    # Collapse multiple spaces
    text = re.sub(r'[ \t]+', ' ', text)
    return text.strip()
