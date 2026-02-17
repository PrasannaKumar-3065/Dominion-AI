from duckduckgo_search import DDGS
import json

def find_easy_apply_jobs(role="Python Developer", location="Remote", limit=10):
    print(f"🕵️‍♂️ Searching for: {role} ({location})...")
    # Strict dorking query for Easy Apply pages
    query = f'site:linkedin.com/jobs "Easy Apply" "{role}" "{location}"'
    
    results = DDGS().text(query, max_results=limit)
    
    job_queue = []
    print(f"\n🔗 Found {len(results)} potential candidates:")
    
    for r in results:
        url = r['href']
        # Clean URL to get the base job view
        if "/view/" in url:
            clean_url = url.split("?")[0] 
            print(f"  - {r['title'][:40]}... -> {clean_url}")
            job_queue.append(clean_url)
            
    return job_queue

if __name__ == "__main__":
    # Test run
    find_easy_apply_jobs()