/-! Model of `blocked` in webtext.py, the rule for sites this tool refuses. -/

/-- Host names as labels, last first: www.x.com is ["com", "x", "www"]. -/
def blocked (list : List (List String)) (host : List String) : Bool := list.any (·.isPrefixOf host)

/-- A listed site is refused with anything put in front of it, and nothing else is. -/
theorem blocked_iff (list : List (List String)) (host) : blocked list host = true ↔ ∃ b ∈ list, ∃ sub, host = b ++ sub := by
  simp only [blocked, List.any_eq_true, List.isPrefixOf_iff_prefix]
  constructor
  · rintro ⟨b, h, s, e⟩; exact ⟨b, h, s, e.symm⟩
  · rintro ⟨b, h, s, e⟩; exact ⟨b, h, s, e.symm⟩

#print axioms blocked_iff

/-- "h host sites...": prints true or false. -/
def main : IO Unit := do
  for line in (← (← IO.getStdin).readToEnd).splitOn "\n" do
    match (line.splitOn " ").filter (· ≠ "") with
    | "h" :: host :: sites => IO.println s!"= {blocked (sites.map fun s => (s.splitOn ".").reverse) (host.splitOn ".").reverse}"
    | _ => pure ()
