from flask import Flask, jsonify, request
from flask_cors import CORS
import json
from datetime import datetime
import os
from collections import defaultdict

app = Flask(__name__)
CORS(app)

# Fichiers de stockage
SCRIPTS_FILE = '/tmp/scripts.json'
BOT_STATS_FILE = '/tmp/bot_stats.json'

# ═══════════════════════════════════════════════════════════
# FONCTIONS UTILITAIRES
# ═══════════════════════════════════════════════════════════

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

# ═══════════════════════════════════════════════════════════
# ROUTE 1: PAGE D'ACCUEIL = STATS PUBLIQUES
# ═══════════════════════════════════════════════════════════

@app.route('/')
def home():
    """
    Page d'accueil avec statistiques publiques
    Accessible par tous sans connexion
    """
    try:
        all_scripts = load_scripts()
        
        # Calcule les stats des scripts
        total_scripts = len(all_scripts)
        unique_users = len(set(s.get('discord_id') for s in all_scripts))
        
        # Scripts aujourd'hui
        today = datetime.now().date().isoformat()
        scripts_today = sum(1 for s in all_scripts if s.get('created_at', '')[:10] == today)
        
        # Type le plus populaire
        types_count = {}
        for s in all_scripts:
            t = s.get('type', 'unknown')
            types_count[t] = types_count.get(t, 0) + 1
        
        most_popular_type = max(types_count.items(), key=lambda x: x[1])[0] if types_count else 'aucun'
        
        # Charge les stats du bot Discord
        bot_stats = {'server_count': 0, 'user_count': 0, 'commands_count': 36}
        if os.path.exists(BOT_STATS_FILE):
            with open(BOT_STATS_FILE, 'r') as f:
                bot_stats = json.load(f)
        
        return jsonify({
            'status': 'API ZenithCode en ligne! ✅',
            'version': '1.0',
            'bot_info': {
                'name': 'ZenithCode',
                'commands': 36,
                'server_count': bot_stats.get('server_count', 0),
                'user_count': bot_stats.get('user_count', 0),
                'uptime': bot_stats.get('uptime', 'N/A')
            },
            'statistics': {
                'total_scripts': total_scripts,
                'total_users': unique_users,
                'scripts_today': scripts_today,
                'most_popular_type': most_popular_type,
                'scripts_by_type': types_count
            },
            'endpoints': {
                'GET /api/scripts/<user_id>': 'Récupère les scripts d\'un utilisateur',
                'POST /api/scripts': 'Ajoute un script',
                'GET /api/stats': 'Statistiques détaillées',
                'POST /api/bot/stats': 'Met à jour les stats du bot',
                'GET /api/bot/stats': 'Récupère les stats du bot'
            }
        })
    except:
        return jsonify({
            'status': 'API ZenithCode en ligne! ✅',
            'version': '1.0',
            'bot_info': {
                'server_count': 0,
                'user_count': 0,
                'commands': 36
            },
            'statistics': {
                'total_scripts': 0,
                'total_users': 0,
                'scripts_today': 0,
                'most_popular_type': 'aucun'
            }
        })

# ═══════════════════════════════════════════════════════════
# ROUTE 2: RÉCUPÉRER LES SCRIPTS D'UN UTILISATEUR (PRIVÉ)
# ═══════════════════════════════════════════════════════════

@app.route('/api/scripts/<user_id>', methods=['GET'])
def get_scripts(user_id):
    """
    Récupère UNIQUEMENT les scripts de l'utilisateur spécifié
    Chaque utilisateur voit UNIQUEMENT ses propres scripts
    """
    try:
        all_scripts = load_scripts()
        
        # FILTRE: Uniquement les scripts de cet utilisateur
        user_scripts = [s for s in all_scripts if s.get('discord_id') == user_id]
        
        # Trie par date (plus récent d'abord)
        user_scripts.sort(key=lambda x: x.get('created_at', ''), reverse=True)
        
        return jsonify(user_scripts)
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

# ═══════════════════════════════════════════════════════════
# ROUTE 3: AJOUTER UN SCRIPT (APPELÉ PAR LE BOT)
# ═══════════════════════════════════════════════════════════

@app.route('/api/scripts', methods=['POST'])
def add_script():
    """
    Ajoute un nouveau script à la base de données
    Appelé automatiquement par le bot Discord
    """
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
        
        # Ajoute et sauvegarde
        all_scripts.append(new_script)
        save_scripts(all_scripts)
        
        return jsonify({'success': True, 'script_id': script_id})
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

# ═══════════════════════════════════════════════════════════
# ROUTE 4: STATS DÉTAILLÉES
# ═══════════════════════════════════════════════════════════

@app.route('/api/stats', methods=['GET'])
def get_stats():
    """Statistiques détaillées avec répartition par jour"""
    try:
        all_scripts = load_scripts()
        
        total_scripts = len(all_scripts)
        unique_users = len(set(s.get('discord_id') for s in all_scripts))
        
        # Scripts par type
        types = {}
        for s in all_scripts:
            t = s.get('type', 'unknown')
            types[t] = types.get(t, 0) + 1
        
        # Scripts par jour (7 derniers jours)
        scripts_per_day = defaultdict(int)
        for s in all_scripts:
            date = s.get('created_at', '')[:10]
            if date:
                scripts_per_day[date] += 1
        
        return jsonify({
            'total_scripts': total_scripts,
            'total_users': unique_users,
            'scripts_by_type': types,
            'scripts_per_day': dict(scripts_per_day)
        })
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

# ═══════════════════════════════════════════════════════════
# ROUTE 5: STATS DU BOT DISCORD (MISE À JOUR)
# ═══════════════════════════════════════════════════════════

@app.route('/api/bot/stats', methods=['POST'])
def update_bot_stats():
    """
    Le bot Discord envoie ses stats ici toutes les heures
    Stats: nombre de serveurs, utilisateurs, uptime
    """
    try:
        data = request.json
        
        bot_stats = {
            'server_count': data.get('server_count', 0),
            'user_count': data.get('user_count', 0),
            'commands_count': data.get('commands_count', 36),
            'uptime': data.get('uptime', ''),
            'last_update': datetime.now().isoformat()
        }
        
        with open(BOT_STATS_FILE, 'w') as f:
            json.dump(bot_stats, f)
        
        return jsonify({'success': True})
    except Exception as e:
        return jsonify({'error': str(e)}), 500

# ═══════════════════════════════════════════════════════════
# ROUTE 6: STATS DU BOT DISCORD (RÉCUPÉRATION)
# ═══════════════════════════════════════════════════════════

@app.route('/api/bot/stats', methods=['GET'])
def get_bot_stats():
    """Récupère les stats du bot Discord"""
    try:
        if os.path.exists(BOT_STATS_FILE):
            with open(BOT_STATS_FILE, 'r') as f:
                return jsonify(json.load(f))
        else:
            return jsonify({
                'server_count': 0,
                'user_count': 0,
                'commands_count': 36,
                'uptime': 'N/A'
            })
    except Exception as e:
        return jsonify({'error': str(e)}), 500

# ═══════════════════════════════════════════════════════════
# ROUTE 7: TEST
# ═══════════════════════════════════════════════════════════

@app.route('/api/test')
def test():
    """Simple test endpoint"""
    return jsonify({
        'status': 'OK',
        'timestamp': datetime.now().isoformat(),
        'host': 'Vercel'
    })

# Pour Vercel
app = app
