import type { Product } from "./types";

export function filterFragrances(products: Product[], query: string, family: string, trait: string) {
  const search = query.trim().toLocaleLowerCase();
  return products.filter(p => {
    const profile = p.profile;
    const text = [p.name, p.description, profile?.nameKo, profile?.brand, ...(profile?.notes ?? [])].join(" ").toLocaleLowerCase();
    return (!search || text.includes(search))
      && (!family || profile?.families.some(f => f.code === family))
      && (!trait || profile?.traits.some(t => t.code === trait));
  });
}
