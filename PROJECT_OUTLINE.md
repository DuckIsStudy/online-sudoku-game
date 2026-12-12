# Online Multiplayer Sudoku Game — Project Outline

## 1. Project Overview & Scope

A web-based **Online Multiplayer Sudoku Game** where two players join a private room, receive the exact same 9×9 Sudoku puzzle, and compete to solve it before a countdown timer expires.

### Scope Boundaries
- Focus on a **simple, functional, responsive website** with only the necessary backend services.
- Keep the UI modern, clean, responsive, and easy to use.
- Keep the code structure simple and maintainable.
- **Out of scope for the MVP:** leaderboards, ELO ratings, spectators, and complex account management.

### Technology Stack
- **Frontend:** ReactJS + TypeScript
- **Styling:** Tailwind CSS
- **Backend:** Python Django + Django REST Framework (DRF)
- **Real-Time Communication:** WebSocket (Django Channels)
- **Database:** PostgreSQL

---

## 2. Website Requirements Analysis

### Core User Flow
1. **Home Page (`/`)**
   - Introduces the Sudoku game.
   - Displays basic game instructions.
   - Displays a **Play Now** button leading to the Game Room Page.
2. **Game Room Page (`/room`)**
   - Lets a player enter a display nickname (lightweight guest identity stored in `sessionStorage`, avoiding complex login/signup).
   - Allows a player to **Create a Private Room** (generates a short shareable room code, e.g. `A7K2P9`).
   - Allows another player to **Join a Room** using a room code.
   - Displays a waiting lobby state until the second player connects.
3. **Sudoku Game Page (`/game/:roomCode`)**
   - Displays an interactive 9×9 Sudoku board.
   - Provides number input controls (on-screen keypad + keyboard support).
   - Displays a synchronized countdown timer.
   - Shows the opponent's live progress (e.g., filled cells / completion percentage, without revealing the opponent's numbers).
   - Synchronizes game progress in real time via WebSocket.
4. **Result Page (`/result/:roomCode`)**
   - Displays the winner (or draw).
   - Displays match results/summary for both players.
   - Provides a **Play Again** button.

### Key Architectural Principles
- **Server-Authoritative Puzzle & Timer:** The puzzle solution remains on the backend and is never sent to the browser, preventing inspection in DevTools and ensuring both players share the same authoritative countdown deadline.
- **Minimal Guest Sessions:** Each browser session receives a generated `player_token` paired with the player's nickname to distinguish Player 1 and Player 2 cleanly without authentication overhead.

---

## 3. Proposed Frontend Page Structure

Using `react-router-dom`, routing maps directly to the four core pages:

| Route | Page Component | Responsibility |
| :--- | :--- | :--- |
| `/` | `HomePage` | Game introduction, rules summary, **Play Now** button |
| `/room` | `GameRoomPage` | Nickname input, Create Room / Join Room forms, Waiting Lobby |
| `/game/:roomCode` | `SudokuGamePage` | Live 9×9 board, number pad, countdown timer, opponent progress |
| `/result/:roomCode` | `ResultPage` | Winner announcement, match summary, **Play Again** button |

### Frontend Folder Structure (`frontend/src/`)

```text
frontend/src/
├── pages/
│   ├── HomePage.tsx
│   ├── GameRoomPage.tsx
│   ├── SudokuGamePage.tsx
│   └── ResultPage.tsx
├── components/
│   ├── layout/          # Navbar, PageContainer
│   ├── room/            # NicknameForm, CreateRoomCard, JoinRoomForm, WaitingLobby
│   ├── game/            # GameHeader, TimerDisplay, OpponentProgress, SudokuBoard, SudokuCell, NumberPad
│   └── result/          # WinnerBanner, MatchStatsCard, ResultActions
├── hooks/
│   └── useGameSocket.ts # Manages WebSocket connection & incoming events
├── services/
│   └── api.ts           # HTTP calls to Django REST Framework
└── types/
    └── game.ts          # TypeScript interfaces for Room, Board, Move, Result
```

---

## 4. Proposed Component Structure

Breaking the UI into small, single-purpose components keeps the code easy to maintain and style responsively with Tailwind CSS:

- **Shared Layout**
  - `PageContainer`: Centers page content with responsive padding (`max-w-4xl mx-auto px-4`) for mobile and desktop viewports.
  - `Navbar`: Minimal header displaying the game title/logo and navigation back to Home.
- **Home Page Components**
  - `HeroSection`: Title, short tagline, and primary **Play Now** call-to-action button.
  - `HowToPlayCard`: Concise bullet points explaining how a two-player timed match works.
- **Game Room Page Components**
  - `NicknameForm`: Input for the player's display name prior to creating or joining a room.
  - `CreateRoomCard`: Action card to create a new private room.
  - `JoinRoomForm`: Room code input, **Join Room** button, and inline error feedback (e.g., invalid code or full room).
  - `WaitingLobby`: Displays the generated room code with a **Copy Code** button, connected player slots (`Player 1` / `Player 2`), and automatic transition to `/game/:roomCode` once both players are connected.
- **Sudoku Game Page Components**
  - `GameHeader`: Displays the room code and `TimerDisplay` (`MM:SS` countdown).
  - `OpponentProgress`: Progress bar showing the opponent's nickname, filled cell count (`X / 81`), and connection status.
  - `SudokuBoard`: Renders the 9×9 grid with distinct Tailwind borders for 3×3 boxes, tracks the active cell, and highlights its row, column, and 3×3 subgrid.
  - `SudokuCell`: Renders an individual cell, distinguishing fixed clue cells (uneditable, bold), valid user entries, and invalid/conflicting entries.
  - `NumberPad`: Responsive grid of buttons `1`–`9` plus `Clear/Erase` for touch/mouse input, paired with keyboard navigation and number entry on desktop.
- **Result Page Components**
  - `WinnerBanner`: Displays Win / Loss / Draw outcome.
  - `MatchStatsCard`: Side-by-side summary of both players (cells solved, completion time, mistakes if tracked).
  - `ResultActions`: **Play Again** and **Back to Home** buttons.

---

## 5. Frontend ↔ Backend Communication

The application uses a **hybrid REST + WebSocket** architecture:

### A. REST API (HTTP via Django REST Framework) — Setup & Summary
Used for one-off request/response actions before and after real-time gameplay:

1. **`POST /api/rooms/`**
   - Player 1 sends `{ nickname, player_token }`.
   - Backend generates a puzzle + solution, creates the room in PostgreSQL, and returns `{ room_code, status }`.
2. **`POST /api/rooms/{room_code}/join/`**
   - Player 2 sends `{ nickname, player_token }`.
   - Backend validates that the room exists and has an open slot, registers Player 2, and returns `{ room_code, status }`.
3. **`GET /api/rooms/{room_code}/`**
   - Fetches the current room state or final match result (supports page refresh recovery on `/game/:roomCode` or `/result/:roomCode`).

### B. WebSocket (via Django Channels) — Real-Time Gameplay
Once a player enters the lobby or active match, the frontend opens a persistent WebSocket connection:

`ws://<backend-host>/ws/game/{room_code}/?player_token={token}`

| Direction | Event Type | Payload Summary | Purpose |
| :--- | :--- | :--- | :--- |
| Client → Server | `player_move` | `{ row, col, value }` | Player enters or clears a number in a cell |
| Client → Server | `forfeit` | `{}` | Player leaves or forfeits mid-match |
| Server → Client | `lobby_update` | `{ players, status }` | Notifies Player 1 when Player 2 joins the Waiting Lobby |
| Server → Client | `game_start` | `{ board, end_time, players }` | Sends the initial 9×9 puzzle and synchronized end timestamp to both players |
| Server → Client | `move_ack` | `{ row, col, value, is_correct, filled_count }` | Confirms/validates the move back to the moving player |
| Server → Client | `opponent_progress` | `{ opponent_filled_count, progress_percent }` | Broadcasts updated progress to the opponent without exposing board values |
| Server → Client | `game_over` | `{ winner_token, reason, results }` | Notifies both players when someone finishes, forfeits, or time expires |

---

## 6. Minimum Backend Services Required

Keeping the backend lean around **Django + DRF + Django Channels + PostgreSQL**:

1. **Django + Django REST Framework (DRF)**
   - Exposes the three REST endpoints (`/api/rooms/`, `/api/rooms/{room_code}/join/`, `/api/rooms/{room_code}/`).
   - Handles request validation and CORS configuration for the React frontend.
2. **Django Channels (ASGI WebSocket Layer)**
   - Provides WebSocket support alongside DRF.
   - Uses a single `SudokuGameConsumer` to manage connect/disconnect events, process `player_move`, and broadcast updates within each `room_code` channel group.
   - Uses `InMemoryChannelLayer` for simple single-server development (configurable to Redis if scaled later).
3. **Sudoku Puzzle & Validation Service (`sudoku.py`)**
   - Generates a valid 9×9 Sudoku puzzle with its `solution_board` and validates cell entries server-side.
4. **PostgreSQL Database (2 Minimal Models)**
   - **`GameRoom`**: `id`, `room_code` (unique 6-character code), `status` (`WAITING`, `IN_PROGRESS`, `FINISHED`), `initial_board`, `solution_board`, `duration_seconds`, `started_at`, `end_time`, `winner_token`.
   - **`RoomPlayer`**: `id`, `room` (FK to `GameRoom`), `player_token`, `nickname`, `current_board`, `filled_count`, `mistakes`, `finished_at`.
5. **Server-Side Match & Timeout Handling**
   - Persists `end_time` on `GameRoom` so both clients stay synchronized, evaluates win/timeout conditions on the server, and records final match results in PostgreSQL.

---

## 7. Implementation Plan

1. **Phase 1: Project Scaffolding & Environment Setup**
   - Set up `backend/` (Django, DRF, Django Channels, ASGI server, PostgreSQL driver) and `frontend/` (React, TypeScript, Tailwind CSS, React Router).
   - Configure PostgreSQL connection, CORS, and WebSocket routing.
2. **Phase 2: Database Models, Sudoku Generator & REST Endpoints**
   - Implement `GameRoom` and `RoomPlayer` models and run database migrations.
   - Build and test the Python Sudoku puzzle generator/validator.
   - Implement and test the room creation, joining, and status REST endpoints.
3. **Phase 3: Real-Time WebSocket Consumer**
   - Implement `SudokuGameConsumer` for lobby updates, `game_start`, `player_move` validation, `opponent_progress` broadcasts, timeout handling, and `game_over` resolution.
4. **Phase 4: Frontend Pages & Responsive UI**
   - Build `HomePage`, `GameRoomPage`, `SudokuGamePage` (`SudokuBoard`, `SudokuCell`, `NumberPad`, `TimerDisplay`, `OpponentProgress`), and `ResultPage` with responsive Tailwind CSS styling.
5. **Phase 5: Frontend-Backend Integration**
   - Connect `api.ts` and `useGameSocket.ts` across all four pages so two browser sessions can create/join a room, play in real time, and view results.
6. **Phase 6: End-to-End Verification & Documentation**
   - Test edge cases (invalid room code, full room rejection, page refresh, timeout win/draw, mobile layout) and document local setup steps in `README.md`.

---

## 8. Open Gameplay Decisions (Pending Confirmation Before Coding)

1. **Wrong number feedback:** Highlight incorrect entries immediately in red (with optional mistake counter) vs. validating only upon board completion.
2. **Timeout winner rule:** When the timer reaches `00:00`, award the win to the player with the most correctly filled cells (tie = Draw).
3. **Match settings:** Fixed default difficulty and timer for the MVP (e.g., Medium, 10 minutes) vs. selectable by the room creator.
