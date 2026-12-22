export interface FragranceProfile {
  slug: string;
  brand: string;
  name: string;
  nameKo: string;
  concentration: string;
  families: { code: string; label: string }[];
  traits: { code: string; label: string }[];
  notes: string[];
  description: string;
  sourceUrl: string;
  sourceCheckedAt: string;
  classificationBasis: string;
  classificationMethod: string;
  longevity: null;
  sillage: null;
}

export interface ProductData {
  id: number;
  name: string;
  origin: string;
  description: string;
  image_url: string | null;
  created_at: string;
  fragrance_profile: FragranceProfile | string | null;
}

export function toProductDto(row: ProductData) {
  const profile: FragranceProfile | null = typeof row.fragrance_profile === 'string'
    ? JSON.parse(row.fragrance_profile) : row.fragrance_profile;
  return {
    id: row.id,
    name: row.name,
    origin: row.origin,
    description: row.description,
    imageUrl: row.image_url,
    createdAt: row.created_at,
    profile,
  };
}
