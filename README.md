# LLM Branch

> **WIP** — Projet en cours de développement ; certaines fonctionnalités peuvent évoluer ou être incomplètes. Amélioration prochaine du RAG.

Interface de chat IA avec **branches**, mémoire multi-niveaux et support multi-providers (Ollama, OpenAI, Mistral, Anthropic).

**Chat** : streaming SSE, multi-providers (Ollama, OpenAI, Mistral, Anthropic).  
**Branches** : bifurcations, historique partagé, graphe React Flow, renommer / supprimer.  
**RAG** : upload de documents, indexation ChromaDB, sources sur les réponses (voir [améliorations RAG](#rag--améliorations-prévues) ci-dessous).

## Stack / Technologies

- **Frontend** : React + Vite, UI de graphe avec React Flow (visualisation des branches).
- **Backend** : Python + FastAPI, serveur ASGI avec Uvicorn, streaming via SSE.
- **Stockage** : SQLite (conversations/messages) + fichiers locaux (uploads).
- **RAG / Vector DB** : ChromaDB pour l’indexation et la recherche vectorielle.
- **LLM Providers** : Ollama (local), OpenAI, Mistral, Anthropic (liteLLM).
- **Dev & déploiement** : Docker Compose (frontend + backend + ChromaDB).

## Prérequis

- Python 3.11+
- Node.js 20+
- [Ollama](https://ollama.com) (optionnel mais recommandé pour le dev local)

## Démarrage rapide

### 1. Backend

```bash
cd backend
python -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp ../.env.example ../.env    # puis éditez les clés API si besoin
uvicorn main:app --reload --port 8000
```

### 2. Frontend

```bash
cd frontend
npm install
npm run dev
```

Ouvrez [http://localhost:5173](http://localhost:5173). Le proxy Vite redirige `/api` vers le backend.

### 3. Ollama (local)

```bash
ollama serve
ollama pull llama3.2
```

### Docker Compose (backend + frontend)

```bash
cp .env.example .env   # configurez les clés si besoin
docker compose up --build
```

- Frontend : [http://localhost:5173](http://localhost:5173)
- Backend : [http://localhost:8000](http://localhost:8000)
- ChromaDB : [http://localhost:8001](http://localhost:8001)

Pour Ollama sur la machine hôte : `OLLAMA_BASE_URL=http://host.docker.internal:11434`

### RAG

1. `docker compose up --build` (lance backend + frontend + ChromaDB)
2. Dans le chat : 📎 pour uploader un document, puis activer **RAG**
3. Posez une question — les extraits pertinents sont injectés au LLM ; bouton **Sources** sur la réponse

### RAG — améliorations prévues

Le RAG fonctionne mais reste à **affiner** :

- **Chunks** : améliorer la découpe (taille, chevauchement, respect des paragraphes / sections).
- **Contexte autour des chunks** : tester de conserver **N messages avant** et **N messages après** chaque extrait indexé, pour mieux ancrer le sens des passages récupérés dans la conversation.

## Fonctionnalités

- **Bifurquer** depuis un message (modale de nom)
- **Fil d'Ariane** et **modale graphe** (⤢) : mind map ou arbre décisionnel
- **Historique partagé** jusqu'au point de fork (contexte LLM + UI)
- **Renommer / supprimer** une branche
- **RAG** : PDF/DOCX/TXT/MD, toggle RAG, bouton Sources sur les réponses


## API principale

| Méthode | Route | Description |
|---------|-------|-------------|
| GET | `/models` | Modèles disponibles |
| GET/POST | `/conversations` | Liste / création |
| PATCH | `/conversations/{id}/model` | Modèle actif |
| GET | `/conversations/{id}/tree` | Graphe branches + `active_path` |
| GET/POST | `/conversations/{id}/messages` | Messages (POST = SSE) |
| POST | `/conversations/{id}/messages/{msg_id}/fork` | Créer une branche |
| PATCH | `/conversations/{id}/branches/{branch_id}` | Renommer |
| DELETE | `/conversations/{id}/branches/{branch_id}` | Supprimer (+ sous-branches) |