# LLM Branch

Interface de chat IA avec branches, mémoire multi-niveaux et support multi-providers (Ollama, OpenAI, Mistral, Anthropic).

**Phase 1** : squelette fonctionnel — chat, streaming SSE, switch de modèle.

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

Le frontend attend que le backend réponde sur `/health` (le démarrage peut prendre quelques secondes à cause de LiteLLM).

- Frontend : [http://localhost:5173](http://localhost:5173)
- Backend : [http://localhost:8000](http://localhost:8000)

Pour Ollama sur la machine hôte (hors Docker), utilisez dans Paramètres ou `.env` :
`OLLAMA_BASE_URL=http://host.docker.internal:11434`

## Structure

Voir [architecture.md](./architecture.md) pour le plan complet (phases 2–4 : branches, mémoire, RAG).

```
llm-branch/
├── backend/          # FastAPI + SQLite + LiteLLM
├── frontend/         # React (Vite) + Zustand
├── docker-compose.yml
└── architecture.md
```

## API (phase 1)

| Méthode | Route | Description |
|---------|-------|-------------|
| GET | `/models` | Modèles Ollama + API configurés |
| GET/POST | `/conversations` | Liste / création |
| PATCH | `/conversations/{id}/model` | Changer le modèle actif |
| GET/POST | `/conversations/{id}/messages` | Messages (POST = SSE stream) |

## Variables d'environnement

Copiez `.env.example` vers `.env` à la racine du projet.
