import requests
from collections import Counter
import json
import os

# Configuration
CACHE_DIR = ".dictionary_cache"
if not os.path.exists(CACHE_DIR):
    os.makedirs(CACHE_DIR)

# Configuration des accents pour la normalisation
ACCENT_MAP = {
    'é': 'e', 'è': 'e', 'ê': 'e', 'ë': 'e',
    'à': 'a', 'â': 'a', 'ä': 'a',
    'î': 'i', 'ï': 'i',
    'ô': 'o', 'ö': 'o',
    'ù': 'u', 'û': 'u', 'ü': 'u',
    'ç': 'c'
}

def deaccent(text):
    """Supprime les accents d'une chaîne de caractères"""
    text = text.lower()
    for accented, unaccented in ACCENT_MAP.items():
        text = text.replace(accented, unaccented)
    return text

# Dictionnaires disponibles avec leurs URLs (sources fiables)
DICTIONARIES = {
    '1': {
        'name': '🇬🇧 Anglais',
        'url': 'https://raw.githubusercontent.com/dwyl/english-words/master/words.txt',
        'encoding': 'utf-8'
    },
    '2': {
        'name': '🇫🇷 Français',
        'url': 'https://raw.githubusercontent.com/words/an-array-of-french-words/master/index.json',
        'encoding': 'utf-8',
        'is_json': True
    },
    '3': {
        'name': '🇪🇸 Espagnol',
        'url': 'https://raw.githubusercontent.com/words/an-array-of-spanish-words/master/index.json',
        'encoding': 'utf-8',
        'is_json': True
    },
    '4': {
        'name': '🇩🇪 Allemand',
        'url': 'https://raw.githubusercontent.com/words/an-array-of-german-words/master/index.json',
        'encoding': 'utf-8',
        'is_json': True
    },
    '5': {
        'name': '🇮🇹 Italien',
        'url': 'https://raw.githubusercontent.com/words/an-array-of-italian-words/master/index.json',
        'encoding': 'utf-8',
        'is_json': True
    }
}

# Dictionnaire de secours pour le français (si l'URL principale échoue)
FALLBACK_FRENCH = [
    "bonjour", "merci", "comment", "pourquoi", "maison", "jardin", "soleil",
    "lune", "etoile", "plage", "montagne", "riviere", "livre", "stylo",
    "table", "chaise", "fenetre", "porte", "jambon", "fromage", "pain",
    "eau", "vin", "cafe", "the", "chocolat", "fraise", "pomme", "orange"
]

def load_dictionary(lang_choice, min_length=3, max_length=15):
    """
    Charge un dictionnaire depuis le cache local ou le télécharge si nécessaire.
    """
    lang_info = DICTIONARIES[lang_choice]
    cache_file = os.path.join(CACHE_DIR, f"{lang_choice}_{min_length}_{max_length}.json")
    
    # 1. Tenter de charger depuis le cache
    if os.path.exists(cache_file):
        print(f"📦 Chargement de {lang_info['name']} depuis le cache...")
        try:
            with open(cache_file, 'r', encoding='utf-8') as f:
                cached_data = json.load(f)
                
            # Convertir les données chargées en format utilisable (dict -> Counter)
            words_by_length = {}
            total = 0
            for length_str, word_list in cached_data.items():
                length = int(length_str)
                words_by_length[length] = []
                for item in word_list:
                    # item est [original, normalized, counts_dict]
                    words_by_length[length].append((item[0], item[1], Counter(item[2])))
                    total += 1
            
            print(f"✅ {total} mots chargés depuis le cache.")
            return words_by_length
        except Exception as e:
            print(f"⚠️ Erreur lors de la lecture du cache : {e}")

    # 2. Téléchargement si pas de cache
    print(f"🌐 Téléchargement du dictionnaire {lang_info['name']}...")
    try:
        response = requests.get(lang_info['url'], timeout=15)
        response.raise_for_status()
        
        words_by_length = {}
        total_filtered = 0
        
        if lang_info.get('is_json', False):
            data = response.json()
            word_list = data if isinstance(data, list) else data.get('words', [])
        else:
            word_list = response.text.splitlines()
        
        for word in word_list:
            if not isinstance(word, str):
                word = str(word)
            
            word = word.strip()
            word_clean = ''.join([c for c in word if c.isalpha()])
            
            if min_length <= len(word_clean) <= max_length and len(word_clean) == len(word):
                length = len(word_clean)
                if length not in words_by_length:
                    words_by_length[length] = []
                
                word_norm = deaccent(word_clean)
                word_counts = Counter(word_norm)
                words_by_length[length].append((word_clean, word_norm, word_counts))
                total_filtered += 1
        
        # 3. Sauvegarder dans le cache pour la prochaine fois
        try:
            # On convertit les Counters en dicts pour le JSON
            cache_data = {}
            for length, items in words_by_length.items():
                cache_data[length] = [[i[0], i[1], dict(i[2])] for i in items]
            
            with open(cache_file, 'w', encoding='utf-8') as f:
                json.dump(cache_data, f, ensure_ascii=False)
            print(f"💾 Dictionnaire mis en cache localement.")
        except Exception as e:
            print(f"⚠️ Impossible de créer le cache : {e}")
            
        print(f"✅ {total_filtered} mots chargés.")
        return words_by_length
        
    except requests.RequestException as e:
        print(f"⚠️ Erreur de téléchargement : {e}")
        
        if lang_choice == '2': # Secours Français
            print("📖 Utilisation du dictionnaire de secours...")
            words_by_length = {}
            for word in FALLBACK_FRENCH:
                if min_length <= len(word) <= max_length:
                    length = len(word)
                    if length not in words_by_length:
                        words_by_length[length] = []
                    word_norm = deaccent(word)
                    words_by_length[length].append((word, word_norm, Counter(word_norm)))
            return words_by_length
        
        return {}

def find_all_possible_words(letters, dictionary_by_length, min_word_length=3):
    """
    Trouve tous les mots possibles à partir des lettres données
    """
    letters_clean = ''.join([c for c in letters.lower() if c.isalpha()])
    
    if not letters_clean:
        return {}
    
    # Version sans accents pour la recherche
    letters_no_accent = deaccent(letters_clean)
    letter_count = Counter(letters_no_accent)
    max_possible_length = len(letters_no_accent)
    
    results = {}
    
    print(f"\n🔍 Recherche de mots avec {len(letters_clean)} lettres...")
    
    for length in range(min_word_length, max_possible_length + 1):
        if length not in dictionary_by_length:
            continue
        
        words_of_length = dictionary_by_length[length]
        found_words = []
        
        for original, normalized, word_count in words_of_length:
            possible = True
            for char, count in word_count.items():
                if letter_count[char] < count:
                    possible = False
                    break
            if possible:
                found_words.append(original)
        
        if found_words:
            results[length] = sorted(found_words)
            print(f"  📏 {length} lettres : {len(found_words)} mot(s)")
    
    return results

def display_results(results, lang_name):
    """Affiche les résultats de manière organisée"""
    if not results:
        print(f"\n❌ Aucun mot trouvé avec ces lettres dans le dictionnaire {lang_name}.")
        return
    
    total_words = sum(len(words) for words in results.values())
    print(f"\n✅ {total_words} mot(s) trouvé(s) au total :\n")
    
    for length in sorted(results.keys()):
        words = results[length]
        print(f"📏 Mots de {length} lettres ({len(words)}) :")
        # Afficher max 20 mots par longueur
        for i, word in enumerate(words[:20], 1):
            print(f"   {i:2}. {word}")
        if len(words) > 20:
            print(f"   ... et {len(words) - 20} autre(s)")
        print()

def save_results(results, letters, lang_name):
    """Sauvegarde les résultats dans un fichier"""
    filename = f"mots_{lang_name[:2]}_{letters}.txt"
    with open(filename, 'w', encoding='utf-8') as f:
        f.write(f"Mots trouvés avec les lettres : {letters}\n")
        f.write(f"Langue : {lang_name}\n")
        f.write("=" * 50 + "\n\n")
        
        for length in sorted(results.keys()):
            f.write(f"Mots de {length} lettres ({len(results[length])}) :\n")
            for word in results[length]:
                f.write(f"  {word}\n")
            f.write("\n")
    
    return filename

def choose_language():
    """Permet à l'utilisateur de choisir la langue"""
    print("\n" + "=" * 60)
    print("🌍 CHOIX DE LA LANGUE")
    print("=" * 60)
    
    for key, info in DICTIONARIES.items():
        print(f"  {key}. {info['name']}")
    
    print("  q. Quitter")
    print("-" * 60)
    
    while True:
        choice = input("\n👉 Votre choix : ").strip()
        
        if choice.lower() == 'q':
            return None
        
        if choice in DICTIONARIES:
            return choice
        
        print("❌ Choix invalide. Veuillez entrer 1, 2, 3, 4, 5 ou q.")

def main():
    print("=" * 70)
    print("🎯 GÉNÉRATEUR DE MOTS MULTILINGUE")
    print("=" * 70)
    print("Entrez un ensemble de lettres, le programme trouvera")
    print("TOUS les mots possibles dans la langue de votre choix")
    print("=" * 70)
    
    # Paramètres
    min_word_len = 3
    max_word_len = 12  # Au-delà, c'est plus lent
    
    while True:
        # Choix de la langue
        lang_choice = choose_language()
        if lang_choice is None:
            print("\n👋 Au revoir !")
            break
        
        lang_info = DICTIONARIES[lang_choice]
        
        # Charger le dictionnaire
        dictionary = load_dictionary(lang_choice, min_word_len, max_word_len)
        
        if not dictionary:
            print(f"\n❌ Impossible de charger le dictionnaire {lang_info['name']}.")
            print("   Vérifiez votre connexion Internet ou réessayez plus tard.\n")
            continue
        
        print(f"\n📖 Dictionnaire {lang_info['name']} chargé avec succès !")
        
        # Boucle de recherche pour cette langue
        while True:
            print("\n" + "-" * 70)
            letters = input(f"🔤 Entrez vos lettres ({lang_info['name']}) : ").strip()
            
            if letters.lower() == 'q':
                print(f"\n🔄 Retour au choix de la langue...")
                break
            
            if letters.lower() == 'qq':
                print("\n👋 Au revoir !")
                return
            
            # Nettoyer l'entrée
            letters_clean = ''.join([c for c in letters if c.isalpha()])
            
            if not letters_clean:
                print("⚠️  Veuillez entrer au moins une lettre.\n")
                continue
            
            if len(letters_clean) < min_word_len:
                print(f"⚠️  Avec seulement {len(letters_clean)} lettre(s), vous ne pourrez former que des mots de {min_word_len} lettres maximum.")
            
            # Trouver tous les mots possibles
            results = find_all_possible_words(letters_clean, dictionary, min_word_len)
            
            # Afficher les résultats
            display_results(results, lang_info['name'])
            
            # Option : sauvegarder dans un fichier
            if results and input("💾 Sauvegarder les résultats dans un fichier ? (o/N) : ").lower() == 'o':
                filename = save_results(results, letters_clean, lang_info['name'])
                print(f"✅ Résultats sauvegardés dans {filename}")

if __name__ == "__main__":
    main()