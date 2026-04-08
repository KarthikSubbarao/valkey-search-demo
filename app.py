import time
from flask import Flask, render_template, request, jsonify
import redis

app = Flask(__name__)

# --- CONFIGURATION ---
VALKEY_HOST = 'localhost'
VALKEY_PORT = 6379
INDEX_NAME = 'idx:products_full'
PER_PAGE = 18

# Initialize Valkey Client
try:
    r = redis.Redis(
        host=VALKEY_HOST, 
        port=VALKEY_PORT, 
        decode_responses=True
    )
    # Check connection
    r.ping()
except Exception as e:
    print(f"⚠️ Valkey Connection Error: {e}")

@app.route('/')
def index():
    """Renders the main search interface."""
    return render_template('index.html')

@app.route('/search')
def search():
    """API endpoint for live search-as-you-type."""
    q = request.args.get('q', '').strip()
    brand = request.args.get('brand', '')
    color = request.args.get('color', '')
    locale = request.args.get('locale', '')
    
    try:
        page = int(request.args.get('page', 1))
    except ValueError:
        page = 1
        
    offset = (page - 1) * PER_PAGE

    # --- PREFIX SEARCH LOGIC ---
    # This ensures "weight lif" becomes "weight lif*" in your Valkey logs
    if not q:
        search_query = "*"
    else:
        words = q.split()
        if len(words) > 1:
            # Join all words except the last, then append * to the last word
            base_phrase = " ".join(words[:-1])
            search_query = f"{base_phrase} {words[-1]}*"
        else:
            # Single word prefix
            search_query = f"{q}*"

    # --- TAG FILTER LOGIC ---
    # Append TAGs using the @field:{val} syntax
    if brand:
        search_query += f" @product_brand:{{{brand}}}"
    if color:
        search_query += f" @product_color:{{{color}}}"
    if locale:
        search_query += f" @product_locale:{{{locale}}}"

    products = []
    total = 0
    search_time_ms = 0
    
    try:
        # Measure performance
        start_time = time.perf_counter()
        
        # Execute FT.SEARCH command
        results = r.execute_command(
            'FT.SEARCH', INDEX_NAME, search_query, 
            'LIMIT', str(offset), str(PER_PAGE)
        )
        
        end_time = time.perf_counter()
        search_time_ms = round((end_time - start_time) * 1000, 2)
        
        # Parse Valkey Search results
        # Format: [total_count, doc_id_1, [fields_1], doc_id_2, [fields_2], ...]
        if results and len(results) > 0:
            total = results[0]
            for i in range(1, len(results), 2):
                doc_id = results[i]
                fields_list = results[i+1]
                
                # Convert the flat list of fields into a dictionary
                doc_dict = {
                    fields_list[j]: fields_list[j+1] 
                    for j in range(0, len(fields_list), 2)
                }
                doc_dict['id'] = doc_id
                products.append(doc_dict)
                
    except Exception as e:
        print(f"❌ Search Error: {e}")
        return jsonify({"error": str(e), "products": [], "total": 0}), 500

    return jsonify({
        "products": products,
        "total": total,
        "search_time": search_time_ms,
        "page": page,
        "has_next": (offset + PER_PAGE) < total
    })

if __name__ == '__main__':
    # Run the Flask development server
    print(f"🚀 Valkey Storefront live at http://localhost:5000")
    app.run(debug=True, host='0.0.0.0', port=5000)