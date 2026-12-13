// ============================================================
// lessons.js: the words and positions for every lesson.
//
// There is no game code here, only data. To add a lesson,
// copy one and change the words and positions.
//
// Positions are written as FEN: one line of text for the board.
//   - Rows go from the top (row 8) to the bottom (row 1), split by "/".
//   - Capital letters are white pieces, small letters are black:
//       K king, Q queen, R rook, B bishop, N knight, P pawn
//   - A number means that many empty squares in a row.
//   - "w" at the end means it's White's turn.
//
// Demo steps:
//   say    what to tell the player
//   dots   show dots where the piece on this square can go
//   spots  light up these squares
//   move   slide a piece, like "d4d7" (from d4 to d7)
// ============================================================

const LESSONS = [
  {
    id: "rook",
    title: "Tower Power",
    piece: "♜︎",
    intro: [
      "The rook looks like a castle tower, and it's one of the strongest pieces on the board.",
      "Each player starts with two rooks, one in each corner.",
      "Let's see how it moves!",
    ],
    demo: {
      fen: "8/3p4/7k/8/3R2P1/8/8/K7 w - - 0 1",
      steps: [
        {
          say: "The rook moves in straight lines: up, down, left or right. The dots show where it can go.",
          dots: "d4",
        },
        {
          say: "It can zoom as far as it wants in one move. But it can't jump! Your own pawn on g4 blocks that road.",
          dots: "d4",
          spots: ["g4"],
        },
        {
          say: "An enemy piece in the way can be captured. Watch!",
          dots: "d4",
          spots: ["d7"],
        },
        {
          say: "Gotcha! The rook landed on the pawn's square and captured it.",
          move: "d4d7",
        },
      ],
    },
  },
];
