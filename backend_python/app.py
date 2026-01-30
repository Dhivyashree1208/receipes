from flask import Flask, request, jsonify
from flask_cors import CORS
from pymongo import MongoClient
from dotenv import load_dotenv
import os
import re
import math

load_dotenv()

app = Flask(__name__)
CORS(app)

MONGO_URI = os.getenv('MONGO_URI')
client = MongoClient(MONGO_URI)
db = client.get_database()
collection = db.recipes

# Helper for numeric filters
def apply_numeric_filter(query, field, value):
    if not value:
        return
    
    operator = None
    num_val = None
    
    if value.startswith('>='):
        operator = '$gte'
        val_str = value[2:]
    elif value.startswith('<='):
        operator = '$lte'
        val_str = value[2:]
    elif value.startswith('>'):
        operator = '$gt'
        val_str = value[1:]
    elif value.startswith('<'):
        operator = '$lt'
        val_str = value[1:]
    else:
        try:
            query[field] = float(value)
            return
        except ValueError:
            return

    try:
        num_val = float(val_str)
        if field not in query:
            query[field] = {}
        query[field][operator] = num_val
    except ValueError:
        pass

@app.route('/api/recipes', methods=['GET'])
def get_recipes():
    try:
        page = int(request.args.get('page', 1))
        limit = int(request.args.get('limit', 10))
        sort_param = request.args.get('sort', '-rating')
        
        sort_order = -1 if sort_param.startswith('-') else 1
        sort_field = sort_param[1:] if sort_param.startswith('-') else sort_param
        
      
        if not sort_field: sort_field = 'rating'

        skip = (page - 1) * limit
        
        cursor = collection.find().sort(sort_field, sort_order).skip(skip).limit(limit)
        recipes = list(cursor)
        
    
        for r in recipes:
            r['id'] = str(r['_id'])
            del r['_id']
            
        total = collection.count_documents({})
        
        return jsonify({
            "page": page,
            "limit": limit,
            "total": total,
            "totalPages": math.ceil(total / limit),
            "data": recipes
        })
    except Exception as e:
        return jsonify({"message": str(e)}), 500

@app.route('/api/recipes/search', methods=['GET'])
def search_recipes():
    try:
        title = request.args.get('title')
        cuisine = request.args.get('cuisine')
        calories = request.args.get('calories')
        total_time = request.args.get('total_time')
        rating = request.args.get('rating')
        
        query = {}
        
    
        if title:
            keywords = title.strip().split()
            if len(keywords) == 1:
                query['title'] = {'$regex': keywords[0], '$options': 'i'}
            else:
                and_conditions = []
                for kw in keywords:
                    and_conditions.append({'title': {'$regex': kw, '$options': 'i'}})
                if '$and' not in query:
                    query['$and'] = []
                query['$and'].extend(and_conditions)
                
        # Flexible search
        if cuisine:
            keywords = cuisine.strip().split()
            if len(keywords) == 1:
                query['cuisine'] = {'$regex': keywords[0], '$options': 'i'}
            else:
                and_conditions = []
                for kw in keywords:
                    and_conditions.append({'cuisine': {'$regex': kw, '$options': 'i'}})
                if '$and' not in query:
                    query['$and'] = []
                query['$and'].extend(and_conditions)
        
        apply_numeric_filter(query, 'total_time', total_time)
        apply_numeric_filter(query, 'rating', rating)
        
        if calories:
             apply_numeric_filter(query, 'nutrients.calories', calories)

        page = int(request.args.get('page', 1))
        limit = int(request.args.get('limit', 10))
        skip = (page - 1) * limit
        
        total = collection.count_documents(query)
        cursor = collection.find(query).skip(skip).limit(limit)
        recipes = list(cursor)
        
        for r in recipes:
            r['id'] = str(r['_id'])
            del r['_id']
            
        return jsonify({
            "page": page,
            "limit": limit,
            "total": total,
            "totalPages": math.ceil(total / limit),
            "data": recipes
        })

    except Exception as e:
        return jsonify({"message": str(e)}), 500

if __name__ == '__main__':
    app.run(port=int(os.getenv('PORT', 5000)), debug=True)
