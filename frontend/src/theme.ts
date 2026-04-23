export const theme = {
  colors: {
    bg: "#080706",
    surface: "#161412",
    surfaceElevated: "#1E1C1A",
    borderSubtle: "rgba(235, 229, 217, 0.08)",
    borderAccent: "rgba(201, 168, 115, 0.28)",
    textPrimary: "#EBE5D9",
    textSecondary: "#9E988E",
    textMuted: "#6b665d",
    accent: "#C9A873",
    accentInk: "#080706",
    danger: "#8C2A2F",
    success: "#4A6B53",
    overlay: "rgba(8, 7, 6, 0.88)",
  },
  emotion: {
    milestone: "#C9A873",
    good: "#4A6B53",
    bad: "#a66a2e",
    trauma: "#8C2A2F",
    neutral: "rgba(235, 229, 217, 0.25)",
  },
  font: {
    heading: "PlayfairDisplay_600SemiBold",
    headingItalic: "PlayfairDisplay_600SemiBold_Italic",
    body: "IBMPlexSans_400Regular",
    bodyMedium: "IBMPlexSans_500Medium",
  },
  space: { xs: 4, sm: 8, md: 16, lg: 24, xl: 32, xxl: 48 },
  radius: { sm: 4, md: 8, lg: 16, pill: 100 },
};

export type LifeEvent = {
  id: string;
  age: number;
  year: number;
  titulo: string;
  texto: string;
  stats_delta: Record<string, number>;
  emotion: "milestone" | "good" | "bad" | "neutral" | "trauma";
  is_decision: boolean;
  decision_id?: string | null;
  decision_question?: string | null;
  decision_options?: { texto: string; stats: Record<string, number>; consecuencia: string }[] | null;
  chosen_option_index?: number | null;
  is_chapter: boolean;
  chapter_name?: string | null;
};

export type Life = {
  id: string;
  nombre: string;
  genero: string;
  pais: string;
  ciudad: string;
  cultura: string;
  clase_social: string;
  clase_desc: string;
  padre: string;
  madre: string;
  relacion_padres: string;
  hermanos: string[];
  personalidad: string[];
  talento_innato: string;
  nacimiento_narrativa: string;
  age: number;
  year_born: number;
  current_year: number;
  alive: boolean;
  cause_of_death?: string | null;
  obituario?: string | null;
  stats: Record<string, number>;
  events: LifeEvent[];
  pending_decision?: LifeEvent | null;
  created_at: string;
};

const API_URL = process.env.EXPO_PUBLIC_BACKEND_URL + "/api";

async function handle(r: Response) {
  if (!r.ok) {
    const txt = await r.text();
    throw new Error(`${r.status}: ${txt}`);
  }
  return r.json();
}

export const api = {
  createLife: async (payload: { nombre?: string; genero?: string }) =>
    handle(await fetch(`${API_URL}/life/create`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    })) as Promise<Life>,
  getLife: async (id: string) =>
    handle(await fetch(`${API_URL}/life/${id}`)) as Promise<Life>,
  ageUp: async (id: string) =>
    handle(await fetch(`${API_URL}/life/${id}/age-up`, { method: "POST" })) as Promise<Life>,
  decide: async (id: string, option_index: number) =>
    handle(await fetch(`${API_URL}/life/${id}/decision`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ option_index }),
    })) as Promise<Life>,
  listLives: async () => handle(await fetch(`${API_URL}/lives`)) as Promise<Life[]>,
  deleteLife: async (id: string) =>
    handle(await fetch(`${API_URL}/life/${id}`, { method: "DELETE" })),
  share: async (id: string) =>
    handle(await fetch(`${API_URL}/life/${id}/share`)) as Promise<{ text: string }>,
  getActions: async (id: string) =>
    handle(await fetch(`${API_URL}/life/${id}/actions`)) as Promise<{ actions: ActionItem[] }>,
  doAction: async (id: string, action_id: string) =>
    handle(await fetch(`${API_URL}/life/${id}/action`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ action_id }),
    })) as Promise<Life>,
};

export type ActionItem = {
  id: string;
  categoria: string;
  label: string;
  emoji: string;
  cost: number;
};
