/-! Model of `blocked` in webtext.py, the rule for sites this tool refuses. -/

/-- Host names as labels, last first: www.x.com is ["com", "x", "www"]. -/
def blocked {α} [BEq α] (list : List (List α)) (host : List α) : Bool := list.any (·.isPrefixOf host)

/-- A listed site is refused with anything put in front of it, and nothing else is. -/
theorem blocked_iff {α} [BEq α] [LawfulBEq α] (list : List (List α)) (host) : blocked list host = true ↔ ∃ b ∈ list, ∃ sub, host = b ++ sub := by
  simp only [blocked, List.any_eq_true, List.isPrefixOf_iff_prefix]
  constructor
  · rintro ⟨b, h, s, e⟩; exact ⟨b, h, s, e.symm⟩
  · rintro ⟨b, h, s, e⟩; exact ⟨b, h, s, e.symm⟩

#print axioms blocked_iff

/-! Model of `listed` in webtext.py for plain (ASCII) spellings: undo %XX, drop final dots, lower the case, split into labels.
Text is a list of character codes: 37 is '%', 46 is '.'. -/

def hexVal (c : Nat) : Option Nat :=
  if 48 ≤ c ∧ c ≤ 57 then some (c - 48) else if 65 ≤ c ∧ c ≤ 70 then some (c - 55) else if 97 ≤ c ∧ c ≤ 102 then some (c - 87) else none

def hexPair : List Nat → Option Nat
  | a :: b :: _ => match hexVal a, hexVal b with
    | some x, some y => some (16 * x + y)
    | _, _ => none
  | _ => none

/-- %XX becomes the character with that code; a '%' without two hex digits after it stays. `skip` counts hex digits already used. -/
def decodeFrom (skip : Nat) : List Nat → List Nat
  | [] => []
  | c :: rest =>
    if skip > 0 then decodeFrom (skip - 1) rest
    else if c = 37 then
      match hexPair rest with
      | some v => v :: decodeFrom 2 rest
      | none => c :: decodeFrom 0 rest
    else c :: decodeFrom 0 rest
def decode (l : List Nat) : List Nat := decodeFrom 0 l

def lower (c : Nat) : Nat := if 65 ≤ c ∧ c ≤ 90 then c + 32 else c
def stripDots (l : List Nat) : List Nat := (l.reverse.dropWhile (· == 46)).reverse
def splitDots (l : List Nat) : List (List Nat) :=
  l.foldr (fun c acc => if c = 46 then [] :: acc else match acc with | h :: t => (c :: h) :: t | [] => [[c]]) [[]]
/-- The labels the rule compares, last first, for a host name as typed. -/
def labels (spelling : List Nat) : List (List Nat) := (splitDots ((stripDots (decode spelling)).map lower)).reverse
def refused (list : List (List (List Nat))) (spelling : List Nat) : Bool := blocked list (labels spelling)

def hexDigit (upper : Bool) (n : Nat) : Nat := if n < 10 then 48 + n else (if upper then 55 else 87) + n
/-- A spelling of a name: each character either as itself, or as %XX with each hex digit in upper or lower case. -/
def spell : List (Nat × Option (Bool × Bool)) → List Nat
  | [] => []
  | (c, none) :: r => c :: spell r
  | (c, some (u, v)) :: r => 37 :: hexDigit u (c / 16) :: hexDigit v (c % 16) :: spell r

theorem hexVal_hexDigit (u : Bool) (n : Nat) (h : n < 16) : hexVal (hexDigit u n) = some n := by
  have : ∀ u : Bool, ∀ n : Fin 16, hexVal (hexDigit u n.val) = some n.val := by decide
  exact this u ⟨n, h⟩

/-- Writing any characters of a name as %XX and undoing it gives the name back (the name itself has no '%'). -/
theorem decode_spell (l : List (Nat × Option (Bool × Bool))) (ok : ∀ p ∈ l, p.1 ≠ 37 ∧ p.1 < 256) : decode (spell l) = l.map (·.1) := by
  unfold decode
  induction l with
  | nil => rfl
  | cons p r ih =>
    have hp := ok p (by simp)
    have ih := ih (fun q hq => ok q (by simp [hq]))
    obtain ⟨c, m⟩ := p
    cases m with
    | none => simp [spell, decodeFrom, hp.1, ih]
    | some uv =>
      obtain ⟨u, v⟩ := uv
      have h1 : c / 16 < 16 := by have := hp.2; simp at this; omega
      have h2 : c % 16 < 16 := by omega
      have h3 : 16 * (c / 16) + c % 16 = c := by omega
      simp [spell, decodeFrom, hexPair, hexVal_hexDigit, h1, h2, h3, ih]

theorem decode_plain (l : List Nat) (ok : ∀ c ∈ l, c ≠ 37) : decode l = l := by
  unfold decode
  induction l with
  | nil => rfl
  | cons c r ih => simp [decodeFrom, ok c (by simp), ih (fun q hq => ok q (by simp [hq]))]

/-- So the verdict on a name does not depend on which of its characters are written as %XX. -/
theorem refused_spell (list) (l : List (Nat × Option (Bool × Bool))) (ok : ∀ p ∈ l, p.1 ≠ 37 ∧ p.1 < 256) :
    refused list (spell l) = refused list (l.map (·.1)) := by
  have plain : decode (l.map (·.1)) = l.map (·.1) := by
    apply decode_plain
    intro c hc
    obtain ⟨p, hp, rfl⟩ := List.mem_map.mp hc
    exact (ok p hp).1
  simp [refused, labels, decode_spell l ok, plain]

/-- And a spelling is refused exactly when what it decodes to is a listed site with anything in front. -/
theorem refused_iff (list) (spelling : List Nat) : refused list spelling = true ↔ ∃ b ∈ list, ∃ sub, labels spelling = b ++ sub :=
  blocked_iff list (labels spelling)

#print axioms decode_spell
#print axioms refused_spell
#print axioms refused_iff

def codes (s : String) : List Nat := s.toList.map Char.toNat

/-- "h host sites...": prints true or false. "n spelling sites...": the same after undoing %XX, final dots and upper case. -/
def main : IO Unit := do
  for line in (← (← IO.getStdin).readToEnd).splitOn "\n" do
    match (line.splitOn " ").filter (· ≠ "") with
    | "h" :: host :: sites => IO.println s!"= {blocked (sites.map fun s => (s.splitOn ".").reverse) (host.splitOn ".").reverse}"
    | "n" :: spelling :: sites => IO.println s!"= {refused (sites.map fun s => (splitDots (codes s)).reverse) (codes spelling)}"
    | _ => pure ()
