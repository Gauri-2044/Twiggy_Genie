// Demo data. Replace with your Commerce API.
export type Profile = { diet: "veg" | "jain" | "eggetarian" | "nonveg"; allergens: string[]; budget: number };
export type Dish = { id: string; name: string; emoji: string; price: number; mins: number; spicy: boolean;
  type: "veg" | "egg" | "nonveg"; jain: boolean; allergens: string[] };
const d = (id: string, name: string, emoji: string, price: number, mins: number, spicy: boolean,
  type: Dish["type"], jain: boolean, allergens: string[] = []): Dish =>
  ({ id, name, emoji, price, mins, spicy, type, jain, allergens });
export const dishes = [
  d("1", "Paneer tikka", "🍢", 249, 25, true, "veg", false, ["dairy"]),
  d("2", "Veg biryani", "🍛", 229, 30, true, "veg", false),
  d("3", "Masala dosa", "🥞", 149, 20, false, "veg", false),
  d("4", "Jain thali", "🍱", 279, 28, false, "veg", true, ["dairy"]),
  d("5", "Schezwan noodles", "🍜", 199, 22, true, "veg", false, ["gluten"]),
  d("6", "Peanut chaat", "🥗", 129, 15, true, "veg", false, ["peanut"]),
  d("7", "Egg roll", "🌯", 139, 18, true, "egg", false, ["egg", "gluten"]),
  d("8", "Chicken biryani", "🍗", 299, 35, true, "nonveg", false),
];
export const allowed = (x: Dish, p: Profile) =>
  !x.allergens.some(a => p.allergens.includes(a)) &&
  (p.diet === "nonveg" || (p.diet === "eggetarian" && x.type !== "nonveg") ||
   (p.diet === "veg" && x.type === "veg") || (p.diet === "jain" && x.jain));
