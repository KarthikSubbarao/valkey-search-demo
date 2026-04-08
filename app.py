import time
from flask import Flask, render_template, request
import redis

app = Flask(__name__)

# --- CONFIGURATION ---
VALKEY_HOST = 'localhost'
VALKEY_PORT = 6379
INDEX_NAME = 'idx:products_full'
PER_PAGE = 18

try:
    r = redis.Redis(host=VALKEY_HOST, port=VALKEY_PORT, decode_responses=True)
    r.ping()
except Exception as e:
    print(f"⚠️ Connection Error: {e}")

@app.route('/')
def index():
    # 1. Capture Form & Pagination Data
    q = request.args.get('q', '').strip()
    brand = request.args.get('brand', '')
    min_p = request.args.get('min_p', '')
    max_p = request.args.get('max_p', '')
    
    # Pagination: Get current page, default to 1
    try:
        page = int(request.args.get('page', 1))
    except ValueError:
        page = 1
    offset = (page - 1) * PER_PAGE

    # 2. Build Query
    search_query = q if q else "*"
    if brand:
        search_query += f" @product_brand:{{{brand}}}"
    if min_p or max_p:
        p_min = min_p if min_p else "-inf"
        p_max = max_p if max_p else "+inf"
        search_query += f" @price:[{p_min} {p_max}]"

    # 3. Execute Search & Track Speed
    products = []
    total = 0
    search_time_ms = 0
    
    try:
        start_time = time.perf_counter()
        
        # FT.SEARCH <index> <query> LIMIT <offset> <num>
        results = r.execute_command(
            'FT.SEARCH', INDEX_NAME, search_query, 
            'LIMIT', str(offset), str(PER_PAGE)
        )
        
        end_time = time.perf_counter()
        search_time_ms = round((end_time - start_time) * 1000, 2)
        
        if results:
            total = results[0]
            for i in range(1, len(results), 2):
                doc_id = results[i]
                fields_list = results[i+1]
                doc_dict = {fields_list[j]: fields_list[j+1] for j in range(0, len(fields_list), 2)}
                doc_dict['id'] = doc_id
                products.append(doc_dict)
                
    except Exception as e:
        print(f"Query Error: {e}")

    return render_template(
        'index.html', 
        products=products, 
        total=total, 
        page=page, 
        search_time=search_time_ms,
        has_next=(offset + PER_PAGE) < total
    )

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)