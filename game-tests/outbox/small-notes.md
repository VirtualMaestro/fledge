Small things, to be sent together later:

- `grid.watershed`: the comment says each cell takes the label of the seed with the lowest pass, then the fewest steps. Where a later
  cell is higher, the way with the fewest steps may belong to another seed than that of the neighbour: 3 x 2, heights 1 1 1 / 2 1 2,
  seeds at cell 2 (label 1) and 5 (label 2): cell 3 has pass 2 from both and 2 steps from label 2, 3 from label 1, but gets 1. The
  result is the better one, since the parts stay connected; the comment should say that a cell takes the label of a neighbour.
- `atlas`: with `pow2: 1` and a `least_page` that is no power of two, rectangles get sides such as 30, 60.
