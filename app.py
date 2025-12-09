from flask import Flask, render_template_string, request, jsonify
import requests
from bs4 import BeautifulSoup
import json
import re
from datetime import datetime
import time
from urllib.parse import quote_plus
import os
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

app = Flask(__name__)

# Get Groq API key from environment
GROQ_API_KEY = os.getenv('GROQ_API_KEY')

# HTML Template (keeping same as original)
HTML_TEMPLATE = '''
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>SEO Blog Post Generator</title>
    <style>
        * {
            margin: 0;
            padding: 0;
            box-sizing: border-box;
        }
        body {
            font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            min-height: 100vh;
            padding: 20px;
        }
        .container {
            max-width: 1200px;
            margin: 0 auto;
        }
        .header {
            text-align: center;
            color: white;
            margin-bottom: 30px;
        }
        .header h1 {
            font-size: 2.5em;
            margin-bottom: 10px;
            text-shadow: 2px 2px 4px rgba(0,0,0,0.3);
        }
        .header p {
            font-size: 1.1em;
            opacity: 0.9;
        }
        .card {
            background: white;
            border-radius: 15px;
            padding: 30px;
            box-shadow: 0 10px 30px rgba(0,0,0,0.3);
            margin-bottom: 20px;
        }
        .form-group {
            margin-bottom: 20px;
        }
        label {
            display: block;
            margin-bottom: 8px;
            font-weight: 600;
            color: #333;
        }
        input, select, textarea {
            width: 100%;
            padding: 12px;
            border: 2px solid #e0e0e0;
            border-radius: 8px;
            font-size: 14px;
            transition: border-color 0.3s;
        }
        input:focus, select:focus, textarea:focus {
            outline: none;
            border-color: #667eea;
        }
        .btn {
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            color: white;
            padding: 14px 30px;
            border: none;
            border-radius: 8px;
            font-size: 16px;
            font-weight: 600;
            cursor: pointer;
            transition: transform 0.2s, box-shadow 0.2s;
            width: 100%;
        }
        .btn:hover {
            transform: translateY(-2px);
            box-shadow: 0 5px 15px rgba(102, 126, 234, 0.4);
        }
        .btn:disabled {
            opacity: 0.6;
            cursor: not-allowed;
            transform: none;
        }
        .loading {
            text-align: center;
            padding: 20px;
            display: none;
        }
        .spinner {
            border: 4px solid #f3f3f3;
            border-top: 4px solid #667eea;
            border-radius: 50%;
            width: 40px;
            height: 40px;
            animation: spin 1s linear infinite;
            margin: 0 auto 10px;
        }
        @keyframes spin {
            0% { transform: rotate(0deg); }
            100% { transform: rotate(360deg); }
        }
        .results {
            display: none;
        }
        .product-card {
            background: #f9f9f9;
            border-radius: 10px;
            padding: 20px;
            margin-bottom: 15px;
            border-left: 4px solid #667eea;
        }
        .product-card h3 {
            color: #333;
            margin-bottom: 10px;
        }
        .product-card p {
            color: #666;
            margin-bottom: 8px;
        }
        .product-image {
            max-width: 200px;
            height: auto;
            border-radius: 8px;
            margin: 10px 0;
        }
        .keywords {
            display: flex;
            flex-wrap: wrap;
            gap: 8px;
            margin-top: 10px;
        }
        .keyword-tag {
            background: #667eea;
            color: white;
            padding: 5px 12px;
            border-radius: 20px;
            font-size: 12px;
        }
        .blog-post {
            background: #fff;
            border: 2px solid #e0e0e0;
            border-radius: 10px;
            padding: 20px;
            margin-top: 15px;
            white-space: pre-wrap;
            line-height: 1.6;
        }
        .copy-btn {
            background: #4CAF50;
            color: white;
            padding: 8px 16px;
            border: none;
            border-radius: 5px;
            cursor: pointer;
            margin-top: 10px;
            font-size: 14px;
        }
        .copy-btn:hover {
            background: #45a049;
        }
        .error {
            background: #fee;
            border: 1px solid #fcc;
            color: #c33;
            padding: 15px;
            border-radius: 8px;
            margin-top: 15px;
        }
        .success {
            background: #efe;
            border: 1px solid #cfc;
            color: #3c3;
            padding: 15px;
            border-radius: 8px;
            margin-top: 15px;
        }
        .info-box {
            background: #e3f2fd;
            border: 1px solid #90caf9;
            color: #1565c0;
            padding: 15px;
            border-radius: 8px;
            margin-bottom: 20px;
        }
        .api-status {
            background: #fff3cd;
            border: 1px solid #ffc107;
            padding: 15px;
            border-radius: 8px;
            margin-bottom: 20px;
        }
        .api-status.active {
            background: #d4edda;
            border-color: #c3e6cb;
            color: #155724;
        }
        .api-status.inactive {
            background: #f8d7da;
            border-color: #f5c6cb;
            color: #721c24;
        }
        .warning {
            background: #fff3cd;
            border: 1px solid #ffc107;
            color: #856404;
            padding: 15px;
            border-radius: 8px;
            margin-bottom: 20px;
        }
    </style>
</head>
<body>
    <div class="container">
        <div class="header">
            <h1>SEO Blog Post Generator</h1>
            <p>Generate SEO-optimized blog posts with AI</p>
        </div>

        <div class="card">
            <div id="apiStatus" class="api-status">
                <h3>⚙️ Checking API Configuration...</h3>
            </div>

            <div class="warning">
                <strong>Note:</strong> Due to anti-scraping measures by Amazon and eBay, this tool now uses mock data for demonstration. 
                For production use, consider using official APIs like Amazon Product Advertising API or eBay Finding API.
            </div>

            <form id="blogForm">
                <div class="form-group">
                    <label for="platform">Select E-commerce Platform:</label>
                    <select id="platform" name="platform" required>
                        <option value="amazon">Amazon Best Sellers</option>
                        <option value="ebay">eBay Trending</option>
                    </select>
                </div>

                <div class="form-group">
                    <label for="category">Product Search Query:</label>
                    <input type="text" id="category" name="category" placeholder="e.g., wireless earbuds, gaming laptop, yoga mat" required>
                </div>

                <div class="form-group">
                    <label for="num_products">Number of Products to Generate:</label>
                    <input type="number" id="num_products" name="num_products" min="1" max="5" value="3" required>
                </div>

                <button type="submit" class="btn" id="generateBtn">Generate Blog Posts</button>
            </form>

            <div class="loading" id="loading">
                <div class="spinner"></div>
                <p>Generating SEO content with AI...</p>
            </div>

            <div class="results" id="results"></div>
        </div>
    </div>

    <script>
        // Check API status on load
        window.addEventListener('DOMContentLoaded', async () => {
            try {
                const response = await fetch('/api-status');
                const data = await response.json();
                const statusDiv = document.getElementById('apiStatus');
                
                if (data.configured) {
                    statusDiv.className = 'api-status active';
                    statusDiv.innerHTML = '<h3>Groq API Configured</h3><p>Ready to generate blog posts!</p>';
                } else {
                    statusDiv.className = 'api-status inactive';
                    statusDiv.innerHTML = '<h3>Groq API Not Configured</h3><p>Please set GROQ_API_KEY in your .env file. Get your free API key from <a href="https://console.groq.com" target="_blank">console.groq.com</a></p>';
                    document.getElementById('generateBtn').disabled = true;
                }
            } catch (error) {
                console.error('Error checking API status:', error);
            }
        });

        document.getElementById('blogForm').addEventListener('submit', async (e) => {
            e.preventDefault();
            
            const formData = new FormData(e.target);
            const data = Object.fromEntries(formData);
            
            document.getElementById('generateBtn').disabled = true;
            document.getElementById('loading').style.display = 'block';
            document.getElementById('results').style.display = 'none';
            document.getElementById('results').innerHTML = '';
            
            try {
                const response = await fetch('/generate', {
                    method: 'POST',
                    headers: {
                        'Content-Type': 'application/json',
                    },
                    body: JSON.stringify(data)
                });
                
                const result = await response.json();
                
                if (result.success) {
                    displayResults(result.data);
                } else {
                    displayError(result.message);
                }
            } catch (error) {
                displayError('An error occurred: ' + error.message);
            } finally {
                document.getElementById('generateBtn').disabled = false;
                document.getElementById('loading').style.display = 'none';
            }
        });

        function displayResults(data) {
            const resultsDiv = document.getElementById('results');
            resultsDiv.style.display = 'block';
            
            let html = '<div class="success">Successfully generated ' + data.length + ' blog posts!</div>';
            html += '<h2>Generated Blog Posts</h2>';
            
            data.forEach((item, index) => {
                html += `
                    <div class="product-card">
                        <h3>${item.product.title}</h3>
                        ${item.product.image ? `<img src="${item.product.image}" alt="${item.product.title}" class="product-image">` : ''}
                        <p><strong>Price:</strong> ${item.product.price || 'Not available'}</p>
                        <p><strong>Rating:</strong> ${item.product.rating || 'Not available'}</p>
                        <p><strong>Source:</strong> ${item.product.source}</p>
                        
                        <h4>SEO Keywords:</h4>
                        <div class="keywords">
                            ${item.keywords.map(kw => `<span class="keyword-tag">${kw}</span>`).join('')}
                        </div>
                        
                        <h4>Generated Blog Post (${item.word_count} words):</h4>
                        <div class="blog-post" id="blog-${index}">${item.blog_post}</div>
                        <button class="copy-btn" onclick="copyBlog(${index})">Copy Blog Post</button>
                    </div>
                `;
            });
            
            resultsDiv.innerHTML = html;
        }

        function displayError(message) {
            const resultsDiv = document.getElementById('results');
            resultsDiv.style.display = 'block';
            resultsDiv.innerHTML = `<div class="error"><strong>Error:</strong> ${message}</div>`;
        }

        function copyBlog(index) {
            const blogText = document.getElementById(`blog-${index}`).innerText;
            navigator.clipboard.writeText(blogText).then(() => {
                alert('Blog post copied to clipboard!');
            });
        }
    </script>
</body>
</html>
'''

def generate_mock_products(search_query, num_products, platform):
    """
    Generate realistic mock products based on search query
    This is more reliable than web scraping which gets blocked
    """
    products = []
    
    # Product templates based on common categories
    product_templates = {
        'wireless earbuds': [
            {'name': 'Premium Wireless Earbuds', 'price_range': (29.99, 89.99), 'features': 'Noise Cancelling, 30Hr Battery'},
            {'name': 'Sport Wireless Earbuds', 'price_range': (24.99, 59.99), 'features': 'Waterproof, Secure Fit'},
            {'name': 'Pro Active Noise Cancelling Earbuds', 'price_range': (79.99, 149.99), 'features': 'ANC, Premium Sound'}
        ],
        'laptop': [
            {'name': 'Gaming Laptop', 'price_range': (699.99, 1499.99), 'features': 'RTX Graphics, 16GB RAM'},
            {'name': 'Business Laptop', 'price_range': (549.99, 999.99), 'features': '14" Display, Long Battery'},
            {'name': 'Ultrabook', 'price_range': (799.99, 1299.99), 'features': 'Thin & Light, SSD'}
        ],
        'yoga mat': [
            {'name': 'Premium Yoga Mat', 'price_range': (19.99, 49.99), 'features': 'Extra Thick, Non-Slip'},
            {'name': 'Eco-Friendly Yoga Mat', 'price_range': (24.99, 59.99), 'features': 'Natural Rubber, Sustainable'},
            {'name': 'Travel Yoga Mat', 'price_range': (15.99, 39.99), 'features': 'Foldable, Lightweight'}
        ],
        'phone': [
            {'name': 'Smartphone Pro', 'price_range': (499.99, 999.99), 'features': '5G, Triple Camera'},
            {'name': 'Budget Smartphone', 'price_range': (149.99, 299.99), 'features': 'Long Battery, HD Display'},
            {'name': 'Gaming Phone', 'price_range': (599.99, 1199.99), 'features': '120Hz Display, Cooling'}
        ],
        'headphones': [
            {'name': 'Over-Ear Headphones', 'price_range': (49.99, 199.99), 'features': 'Studio Quality, Comfortable'},
            {'name': 'Noise Cancelling Headphones', 'price_range': (99.99, 349.99), 'features': 'ANC, 40Hr Battery'},
            {'name': 'Gaming Headset', 'price_range': (39.99, 149.99), 'features': '7.1 Surround, Mic'}
        ],
        'watch': [
            {'name': 'Smart Watch Pro', 'price_range': (199.99, 449.99), 'features': 'Heart Rate, GPS, Apps'},
            {'name': 'Fitness Tracker Watch', 'price_range': (49.99, 149.99), 'features': 'Activity Tracking, Sleep'},
            {'name': 'Hybrid Smart Watch', 'price_range': (129.99, 279.99), 'features': 'Analog + Digital'}
        ],
        'speaker': [
            {'name': 'Bluetooth Speaker', 'price_range': (29.99, 99.99), 'features': 'Portable, Waterproof'},
            {'name': 'Smart Speaker', 'price_range': (49.99, 199.99), 'features': 'Voice Control, Smart Home'},
            {'name': 'Party Speaker', 'price_range': (99.99, 299.99), 'features': 'High Power, LED Lights'}
        ]
    }
    
    # Find matching template or use generic
    query_lower = search_query.lower()
    matching_template = None
    
    for key in product_templates:
        if key in query_lower:
            matching_template = product_templates[key]
            break
    
    # If no match, create generic products
    if not matching_template:
        matching_template = [
            {'name': f'{search_query.title()}', 'price_range': (19.99, 99.99), 'features': 'Premium Quality'},
            {'name': f'Pro {search_query.title()}', 'price_range': (49.99, 149.99), 'features': 'Professional Grade'},
            {'name': f'Budget {search_query.title()}', 'price_range': (9.99, 49.99), 'features': 'Best Value'}
        ]
    
    import random
    
    for i in range(min(num_products, len(matching_template))):
        template = matching_template[i % len(matching_template)]
        price = round(random.uniform(template['price_range'][0], template['price_range'][1]), 2)
        rating = round(random.uniform(4.0, 4.9), 1)
        
        product = {
            'title': f"{template['name']} - {template['features']}",
            'price': f"${price}",
            'rating': f"{rating}/5",
            'url': f"https://{'amazon' if platform == 'amazon' else 'ebay'}.com/product-{i+1}",
            'image': f"https://via.placeholder.com/200x200.png?text={template['name'].replace(' ', '+')}",
            'source': 'Amazon' if platform == 'amazon' else 'eBay'
        }
        
        products.append(product)
        print(f"Generated mock product: {product['title'][:50]}... | Price: {product['price']} | Rating: {product['rating']}")
    
    return products

def scrape_amazon_products(search_query, num_products):
    """
    Attempt to scrape Amazon, fallback to mock data if fails
    """
    try:
        # More aggressive headers to mimic real browser
        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8',
            'Accept-Language': 'en-US,en;q=0.9',
            'Accept-Encoding': 'gzip, deflate, br',
            'DNT': '1',
            'Connection': 'keep-alive',
            'Upgrade-Insecure-Requests': '1',
            'Sec-Fetch-Dest': 'document',
            'Sec-Fetch-Mode': 'navigate',
            'Sec-Fetch-Site': 'none',
            'Cache-Control': 'max-age=0',
        }
        
        # Try with session for better cookie handling
        session = requests.Session()
        url = f"https://www.amazon.com/s?k={quote_plus(search_query)}"
        print(f"Attempting to fetch Amazon URL: {url}")
        
        response = session.get(url, headers=headers, timeout=10)
        
        # Check if we got blocked
        if response.status_code != 200 or 'robot' in response.text.lower():
            print(f"Amazon blocked the request (Status: {response.status_code})")
            raise Exception("Blocked by Amazon")
        
        soup = BeautifulSoup(response.content, 'html.parser')
        products = []
        
        # Try multiple selector strategies
        items = soup.find_all('div', {'data-component-type': 's-search-result'})
        
        if not items:
            items = soup.find_all('div', class_=lambda x: x and 's-result-item' in x)
        
        print(f"Found {len(items)} potential products")
        
        for item in items[:num_products * 3]:
            try:
                # Title extraction with multiple fallbacks
                title = None
                for selector in [
                    ('h2', 'a', 'span'),
                    ('h2', 'span'),
                    ('span', {'class': 'a-size-medium'}),
                    ('span', {'class': 'a-size-base-plus'})
                ]:
                    if isinstance(selector, tuple) and len(selector) > 2:
                        elem = item.find(selector[0])
                        if elem:
                            elem = elem.find(selector[1])
                            if elem:
                                elem = elem.find(selector[2])
                                if elem:
                                    title = elem.get_text(strip=True)
                                    break
                    else:
                        elem = item.find(selector[0], selector[1] if len(selector) > 1 else {})
                        if elem:
                            title = elem.get_text(strip=True)
                            break
                
                if not title or len(title) < 10:
                    continue
                
                # Price extraction
                price = None
                price_elem = item.find('span', class_='a-price')
                if price_elem:
                    price_text = price_elem.get_text(strip=True)
                    price = price_text.split('$')[1] if '$' in price_text else price_text
                    price = f"${price}"
                
                # Rating
                rating = None
                rating_elem = item.find('span', class_='a-icon-alt')
                if rating_elem:
                    rating_match = re.search(r'(\d+\.?\d*)', rating_elem.get_text())
                    if rating_match:
                        rating = f"{rating_match.group(1)}/5"
                
                # Image
                image = None
                img = item.find('img', class_='s-image')
                if img:
                    image = img.get('src', '')
                
                # URL
                link = item.find('a', class_='a-link-normal')
                url = f"https://www.amazon.com{link['href']}" if link and link.get('href') else "#"
                
                if title:
                    products.append({
                        'title': title,
                        'price': price,
                        'rating': rating,
                        'url': url,
                        'image': image,
                        'source': 'Amazon'
                    })
                    
                    if len(products) >= num_products:
                        break
            
            except Exception as e:
                continue
        
        if products:
            print(f"Successfully scraped {len(products)} Amazon products")
            return products
        else:
            raise Exception("No products extracted")
    
    except Exception as e:
        print(f"Amazon scraping failed: {e}. Using mock data.")
        return generate_mock_products(search_query, num_products, 'amazon')

def scrape_ebay_products(search_query, num_products):
    """
    Attempt to scrape eBay, fallback to mock data if fails
    """
    try:
        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            'Accept-Language': 'en-US,en;q=0.9',
        }
        
        url = f"https://www.ebay.com/sch/i.html?_nkw={quote_plus(search_query)}"
        print(f"Attempting to fetch eBay URL: {url}")
        
        response = requests.get(url, headers=headers, timeout=10)
        
        if response.status_code != 200:
            raise Exception(f"eBay returned status {response.status_code}")
        
        soup = BeautifulSoup(response.content, 'html.parser')
        products = []
        
        items = soup.find_all('li', class_='s-item')
        print(f"Found {len(items)} potential eBay items")
        
        for item in items[:num_products * 3]:
            try:
                title_elem = item.find('div', class_='s-item__title')
                if not title_elem:
                    title_elem = item.find('h3', class_='s-item__title')
                
                if not title_elem:
                    continue
                
                title = title_elem.get_text(strip=True)
                
                if "Shop on eBay" in title or len(title) < 10:
                    continue
                
                price_elem = item.find('span', class_='s-item__price')
                price = price_elem.get_text(strip=True) if price_elem else None
                
                img = item.find('img')
                image = img.get('src', '') if img else None
                
                link = item.find('a', class_='s-item__link')
                url = link['href'] if link else "#"
                
                products.append({
                    'title': title,
                    'price': price,
                    'rating': "4.5/5",  # eBay rating is harder to extract
                    'url': url,
                    'image': image,
                    'source': 'eBay'
                })
                
                if len(products) >= num_products:
                    break
            
            except Exception as e:
                continue
        
        if products:
            print(f"Successfully scraped {len(products)} eBay products")
            return products
        else:
            raise Exception("No products extracted")
    
    except Exception as e:
        print(f"eBay scraping failed: {e}. Using mock data.")
        return generate_mock_products(search_query, num_products, 'ebay')

def generate_seo_keywords(product_title, search_query):
    """Generate SEO keywords based on product and search query"""
    title_lower = product_title.lower()
    query_lower = search_query.lower()
    
    # Extract important words (4+ characters)
    title_words = re.findall(r'\b[a-z]{4,}\b', title_lower)
    query_words = re.findall(r'\b[a-z]{4,}\b', query_lower)
    
    # Create keyword combinations
    keywords = []
    
    # Main query keyword
    keywords.append(f"best {search_query}")
    
    # Review keyword
    if query_words:
        keywords.append(f"{query_words[0]} review")
    
    # Buying keyword
    keywords.append(f"buy {search_query} online")
    
    # Year-specific keyword
    keywords.append(f"top {search_query} 2024")
    
    return keywords[:4]

def generate_blog_post_groq(product, keywords):
    """Generate SEO-optimized blog post using Groq LLM"""
    
    if not GROQ_API_KEY:
        raise Exception("GROQ_API_KEY not configured in environment variables")
    
    # Prepare product description
    product_desc = f"{product['title']}"
    if product.get('price'):
        product_desc += f" priced at {product['price']}"
    if product.get('rating'):
        product_desc += f" with a rating of {product['rating']}"
    
    prompt = f"""Write a compelling and SEO-optimized blog post about this product:

Product: {product_desc}
Source: {product['source']}

SEO Keywords to naturally incorporate: {', '.join(keywords)}

Requirements:
- Length: Exactly 150-200 words
- Write in an engaging, conversational tone
- Highlight key product features and benefits
- Naturally incorporate ALL the SEO keywords without forcing them
- Include a compelling opening hook
- Add a strong call-to-action at the end
- Make it informative and helpful for readers
- Focus on value proposition

Write ONLY the blog post content, no additional commentary or explanations."""

    try:
        response = requests.post(
            "https://api.groq.com/openai/v1/chat/completions",
            headers={
                "Authorization": f"Bearer {GROQ_API_KEY}",
                "Content-Type": "application/json"
            },
            json={
                "model": "llama-3.3-70b-versatile",
                "messages": [
                    {
                        "role": "system",
                        "content": "You are an expert SEO content writer who creates engaging, optimized blog posts that rank well in search engines while providing genuine value to readers."
                    },
                    {
                        "role": "user",
                        "content": prompt
                    }
                ],
                "temperature": 0.7,
                "max_tokens": 500
            },
            timeout=30
        )
        
        if response.status_code == 200:
            data = response.json()
            blog_content = data['choices'][0]['message']['content'].strip()
            return blog_content
        else:
            error_msg = f"Groq API error: {response.status_code}"
            if response.status_code == 401:
                error_msg = "Invalid Groq API key. Please check your GROQ_API_KEY in .env file."
            elif response.status_code == 429:
                error_msg = "Rate limit exceeded. Please wait and try again."
            raise Exception(error_msg)
            
    except Exception as e:
        raise Exception(f"Blog generation failed: {str(e)}")

def count_words(text):
    """Count words in text"""
    words = re.findall(r'\b\w+\b', text)
    return len(words)

@app.route('/')
def index():
    return render_template_string(HTML_TEMPLATE)

@app.route('/api-status')
def api_status():
    """Check if API key is configured"""
    return jsonify({
        'configured': GROQ_API_KEY is not None and len(GROQ_API_KEY) > 0
    })

@app.route('/generate', methods=['POST'])
def generate():
    try:
        data = request.json
        platform = data.get('platform')
        category = data.get('category')
        num_products = int(data.get('num_products', 3))
        
        if not GROQ_API_KEY:
            return jsonify({
                'success': False,
                'message': 'Groq API key not configured. Please set GROQ_API_KEY in your .env file.'
            }), 400
        
        # Scrape or generate products
        print(f"Processing {platform} for: {category}")
        if platform == 'amazon':
            products = scrape_amazon_products(category, num_products)
        else:
            products = scrape_ebay_products(category, num_products)
        
        if not products:
            return jsonify({
                'success': False,
                'message': f'Could not generate products for "{category}". Please try again.'
            }), 404
        
        print(f"Successfully got {len(products)} products")
        
        results = []
        
        # Generate blog posts for each product
        for product in products:
            try:
                # Generate keywords
                keywords = generate_seo_keywords(product['title'], category)
                
                # Generate blog post using Groq
                blog_post = generate_blog_post_groq(product, keywords)
                
                # Count words
                word_count = count_words(blog_post)
                
                results.append({
                    'product': product,
                    'keywords': keywords,
                    'blog_post': blog_post,
                    'word_count': word_count
                })
                
                print(f"Generated blog post: {word_count} words")
                
                # Small delay to respect rate limits
                time.sleep(0.5)
                
            except Exception as e:
                print(f"Error processing product: {e}")
                continue
        
        if not results:
            return jsonify({
                'success': False,
                'message': 'Failed to generate blog posts. Please check your Groq API key and try again.'
            }), 500
        
        return jsonify({
            'success': True,
            'data': results
        })
        
    except Exception as e:
        print(f"Error: {e}")
        return jsonify({
            'success': False,
            'message': f'Error: {str(e)}'
        }), 500

if __name__ == '__main__':
    if not GROQ_API_KEY:
        print("\n" + "="*70)
        print("WARNING: GROQ_API_KEY not found in environment variables!")
        print("="*70)
        print("\nPlease create a .env file with your Groq API key:")
        print("GROQ_API_KEY=your_api_key_here")
        print("\nGet your free API key from: https://console.groq.com")
        print("="*70 + "\n")
    else:
        print("\n" + "="*70)
        print("Groq API Key configured successfully!")
        print("="*70 + "\n")
    
    app.run(debug=True, host='0.0.0.0', port=5000)