from flask import Flask, jsonify, request
from flask_cors import CORS
import json
from datetime import datetime
import os

app = Flask(__name__)
CORS(app)

# Vercel utilise un système de fichiers éphémère
# On utilise un fichier JSON pour stocker les scripts
SCRIPTS_FILE = '/tmp/scripts.json'

def load_scripts():
    """Charge les scripts depuis le fichier JSON"""
    if os.path.exists(SCRIPTS_FILE):
        with open(SCRIPTS_FILE, 'r') as f:
            return json.load(f)
    return []

def save_scripts(scripts):
    """Sauvegarde les scripts dans le fichier JSON"""
    with open(SCRIPTS_FILE, 'w') as f:
        json.dump(scripts, f)

@app.route('/')
def home():
    return jsonify({
        'status': 'API ZenithCode en ligne! ✅',
        'version': '1.0',
        'host': 'Vercel',
        'endpoints': {
            'GET /api/scripts/<user_id>': 'Récupère les scripts',
            'POST /api/scripts': 'Ajoute un script',
            'GET /api/test': 'Test'
        }
    })

@app.route('/api/test')
def test():
    return jsonify({
        'status': 'OK',
        'timestamp': datetime.now().isoformat(),
        'host': 'Vercel'
    })

@app.route('/api/scripts/<user_id>', methods=['GET'])
def get_scripts(user_id):
    try:
        all_scripts = load_scripts()
        
        # Filtre les scripts de cet utilisateur
        user_scripts = [s for s in all_scripts if s.get('discord_id') == user_id]
        
        # Trie par date (plus récent d'abord)
        user_scripts.sort(key=lambda x: x.get('created_at', ''), reverse=True)
        
        return jsonify(user_scripts)
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/scripts', methods=['POST'])
def add_script():
    try:
        data = request.json
        
        # Validation
        required = ['discord_id', 'script_name', 'script_code', 'script_type']
        for field in required:
            if field not in data:
                return jsonify({'error': f'Missing: {field}'}), 400
        
        # Charge les scripts existants
        all_scripts = load_scripts()
        
        # Génère un ID unique
        script_id = len(all_scripts) + 1
        
        # Crée le nouveau script
        new_script = {
            'id': script_id,
            'discord_id': data['discord_id'],
            'name': data['script_name'],
            'code': data['script_code'],
            'type': data['script_type'],
            'created_at': data.get('created_at', datetime.now().isoformat())
        }
        
        # Ajoute à la liste
        all_scripts.append(new_script)
        
        # Sauvegarde
        save_scripts(all_scripts)
        
        return jsonify({
            'success': True,
            'script_id': script_id
        })
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/stats', methods=['GET'])
def get_stats():
    try:
        all_scripts = load_scripts()
        
        total_scripts = len(all_scripts)
        unique_users = len(set(s.get('discord_id') for s in all_scripts))
        
        # Scripts par type
        types = {}
        for s in all_scripts:
            t = s.get('type', 'unknown')
            types[t] = types.get(t, 0) + 1
        
        return jsonify({
            'total_scripts': total_scripts,
            'total_users': unique_users,
            'scripts_by_type': types
        })
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

# Pour Vercel
app = app
