// ============================================================
// board.js: shared code for drawing a chess board.
//
// Both pages use it: free play (play.js) and lessons (lesson.js).
//
// The two main functions:
//   drawBoard(...)   paints the board from a chess.js game
//   tapSquare(...)   handles "tap a piece, then tap a square"
// ============================================================

// The shape for each kind of piece. Both colors use the solid
// shapes, and the CSS paints them white or black.
// (The "︎" stops phones and tablets from showing them as emoji.)
const PIECE_SHAPES = {
  k: "♚︎", // king
  q: "♛︎", // queen
  r: "♜︎", // rook
  b: "♝︎", // bishop
  n: "♞︎", // knight
  p: "♟︎", // pawn
};

const PIECE_NAMES = {
  k: "king", q: "queen", r: "rook", b: "bishop", n: "knight", p: "pawn",
};

// Columns are called "files" (a to h). Rows are "ranks" (1 to 8).
const FILES = ["a", "b", "c", "d", "e", "f", "g", "h"];

// ------------------------------------------------------------
// drawBoard: paints all 64 squares.
//
//   boardEl      the <div> to draw in
//   game         a chess.js game
//   view         what to light up:
//                  selected   the tapped square, like "e2"
//                  lastMove   { from, to } of the last move
//                  dots       squares to show dots on (optional;
//                             if missing, we show where the
//                             selected piece can go)
//                  spots      extra squares to light up (optional)
//   onSquareTap  a function to call when a square is tapped
// ------------------------------------------------------------
function drawBoard(boardEl, game, view, onSquareTap) {
  boardEl.innerHTML = ""; // wipe the old board

  const dots = view.dots || (view.selected ? legalTargets(game, view.selected) : []);
  const spots = view.spots || [];
  const checkedKing = game.in_check() ? findKing(game, game.turn()) : null;

  // Make the 64 squares, starting at the top left (a8).
  for (let rank = 8; rank >= 1; rank--) {
    for (let f = 0; f < 8; f++) {
      const square = FILES[f] + rank; // like "e4"
      const piece = game.get(square); // like { type: "p", color: "w" }, or null

      const button = document.createElement("button");
      button.type = "button";
      button.classList.add("square");
      button.classList.add((f + rank) % 2 === 0 ? "dark" : "light");

      // Highlights
      const last = view.lastMove;
      if (last && (square === last.from || square === last.to)) {
        button.classList.add("last-move");
      }
      if (spots.includes(square)) button.classList.add("spot");
      if (square === view.selected) button.classList.add("selected");
      if (square === checkedKing) button.classList.add("check");
      if (dots.includes(square)) {
        button.classList.add("target");
        if (piece) button.classList.add("capture");
      }

      // The piece
      if (piece) {
        const span = document.createElement("span");
        span.classList.add("piece", piece.color === "w" ? "white" : "black");
        span.textContent = PIECE_SHAPES[piece.type];
        button.appendChild(span);
      }

      // Letters along the bottom, numbers down the left side
      if (rank === 1) addCoord(button, "file", FILES[f]);
      if (f === 0) addCoord(button, "rank", rank);

      // For screen readers: "e2, white pawn"
      button.setAttribute("aria-label", describe(square, piece));

      button.addEventListener("click", () => onSquareTap(square));
      boardEl.appendChild(button);
    }
  }
}

// ------------------------------------------------------------
// tapSquare: what happens when you tap a square.
//
// If a piece is selected and the move is legal, it moves.
// Otherwise, tapping your own piece selects it.
//
// It gives back { selected, move }:
//   selected   the newly selected square (or null)
//   move       the move that was made (or null if none)
// ------------------------------------------------------------
function tapSquare(game, selected, square) {
  // If a piece is already selected, try to move it here.
  if (selected) {
    // chess.js says no (gives back null) if the move breaks the rules.
    // For now, a pawn that reaches the end always becomes a queen.
    const move = game.move({ from: selected, to: square, promotion: "q" });
    if (move) return { selected: null, move: move };
  }

  // Otherwise, select the piece you tapped (if it's that color's turn).
  // Tapping the same piece again un-selects it.
  const piece = game.get(square);
  if (piece && piece.color === game.turn() && square !== selected) {
    return { selected: square, move: null };
  }
  return { selected: null, move: null };
}

// ---------- Small helpers ----------

// Where can the piece on this square go? Ask chess.js.
function legalTargets(game, square) {
  return game.moves({ square: square, verbose: true }).map((move) => move.to);
}

// Find the square of a king. color is "w" or "b".
function findKing(game, color) {
  for (const file of FILES) {
    for (let rank = 1; rank <= 8; rank++) {
      const piece = game.get(file + rank);
      if (piece && piece.type === "k" && piece.color === color) {
        return file + rank;
      }
    }
  }
  return null;
}

function addCoord(button, kind, text) {
  const label = document.createElement("span");
  label.classList.add("coord", kind);
  label.textContent = text;
  button.appendChild(label);
}

function describe(square, piece) {
  if (!piece) return square;
  const color = piece.color === "w" ? "white" : "black";
  return square + ", " + color + " " + PIECE_NAMES[piece.type];
}
