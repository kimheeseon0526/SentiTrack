export interface Product {
  id: number;
  name: string;
  origin: string;
  description: string;
  profile?: FragranceProfile | null;
  imageUrl: string | null;
  createdAt?: string;
}

export interface FragranceProfile {
  slug: string;
  brand: string;
  nameKo: string;
  concentration: string;
  families: { code: string; label: string }[];
  traits: { code: string; label: string }[];
  notes: string[];
  sourceUrl: string;
  sourceCheckedAt: string;
  classificationBasis: string;
}

export type SentimentLabel = "POSITIVE" | "NEGATIVE" | "MIXED" | "NEUTRAL";

export interface Review {
  id: number;
  productId: number;
  userId: number;
  reviewText: string;
  sentimentLabel: SentimentLabel;
  initialLabel: SentimentLabel | null;
  decisionSource: "KOELECTRA" | "GEMINI" | "KOELECTRA_FALLBACK" | null;
  decisionReason: string | null;
  inputTruncated: boolean | null;
  confidenceScore: number;
  modelVersion: string;
  latencyMs: number;
  createdAt?: string;
}

export interface MyReview extends Review {
  productName: string;
  productOrigin: string;
  scentCategory: string;
}

export interface ProductDetail {
  product: Product;
  reviews: Review[];
}

export interface AuthUser {
  token: string;
  email: string;
}
