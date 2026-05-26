# LLM Branch

Interface de chat IA avec **branches**, mémoire multi-niveaux et support multi-providers (Ollama, OpenAI, Mistral, Anthropic).

**Phase 1** : chat, streaming SSE, switch de modèle.  
**Phase 2** : bifurcations, historique partagé, onglets en arbre, graphe React Flow, renommer / supprimer des branches.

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

### RAG (phase 4)

1. `docker compose up --build` (lance backend + frontend + ChromaDB)
2. Dans le chat : 📎 pour uploader un document, puis activer **RAG**
3. Posez une question — les extraits pertinents sont injectés au LLM ; bouton **Sources** sur la réponse

## Fonctionnalités (phase 2)

- **Bifurquer** depuis un message (modale de nom)
- **Onglets** hiérarchiques avec lignes de liaison
- **Historique partagé** jusqu’au point de fork (contexte LLM + UI)
- **Renommer / supprimer** une branche (menu ⋮ sur l’onglet ou modale)
- **Modale graphe** (⤢) : mind map ou arbre décisionnel (paramètres)

## Structure

**Phase 4 (RAG)** : upload PDF/DOCX/TXT/MD par conversation, indexation ChromaDB, toggle RAG, bouton Sources sur les réponses.

Voir [llm_architecture.md](./llm_architecture.md) pour le plan complet (phase 3 : résumés automatiques).

```
llm-branch/
├── backend/          # FastAPI + SQLite + LiteLLM
├── frontend/         # React (Vite) + Zustand + React Flow
├── docker-compose.yml
└── llm_architecture.md
```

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

## Variables d'environnement

Copiez `.env.example` vers `.env` à la racine du projet.
