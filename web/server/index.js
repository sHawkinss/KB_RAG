import path from "node:path";
import { fileURLToPath } from "node:url";
import dotenv from "dotenv";
import express from "express";
import { GoogleGenAI } from "@google/genai";

const __dirname = path.dirname(fileURLToPath(import.meta.url));
// Load root .env so we share API_KEY and FILE_SEARCH_STORE_NAME with Python pipeline
dotenv.config({ path: path.resolve(__dirname, "../../.env") });

const app = express();
app.use(express.json());

const PORT = Number(process.env.WEB_API_PORT || 3001);
const MODEL = process.env.GEMINI_MODEL || "gemini-3.5-flash-lite";
const STORE_DISPLAY_NAME = process.env.STORE_DISPLAY_NAME || "optibot-kb-store";

const SYSTEM_PROMPT = `You are OptiBot, the customer-support bot for OptiSigns.com.
• Tone: helpful, factual, concise.
• Only answer using the uploaded docs.
• Max 5 bullet points; else link to the doc.
• Cite up to 3 "Article URL:" lines per reply.`;

let cachedStoreName = process.env.FILE_SEARCH_STORE_NAME || null;

function getClient() {
  const apiKey = process.env.API_KEY || process.env.GEMINI_API_KEY;
  if (!apiKey) {
    throw new Error("Missing API_KEY in root .env file.");
  }
  return new GoogleGenAI({ apiKey });
}

async function resolveStoreName(ai) {
  if (cachedStoreName) return cachedStoreName;

  const pager = await ai.fileSearchStores.list();
  for await (const store of pager) {
    if (store.displayName === STORE_DISPLAY_NAME) {
      cachedStoreName = store.name;
      return cachedStoreName;
    }
  }
  throw new Error(
    `File Search Store "${STORE_DISPLAY_NAME}" not found. Run "python main.py" first.`
  );
}

app.get("/api/health", async (_req, res) => {
  try {
    const ai = getClient();
    const storeName = await resolveStoreName(ai);
    res.json({ ok: true, model: MODEL, storeName });
  } catch (err) {
    res.status(500).json({ ok: false, error: err.message });
  }
});

app.post("/api/chat", async (req, res) => {
  const message = (req.body?.message || "").trim();
  if (!message) {
    return res.status(400).json({ error: "Message is required." });
  }

  try {
    const ai = getClient();
    const storeName = await resolveStoreName(ai);

    const response = await ai.models.generateContent({
      model: MODEL,
      contents: message,
      config: {
        systemInstruction: SYSTEM_PROMPT,
        tools: [
          {
            fileSearch: {
              fileSearchStoreNames: [storeName],
            },
          },
        ],
      },
    });

    res.json({
      reply: response.text || "No response generated.",
      storeName,
      model: MODEL,
    });
  } catch (err) {
    console.error("Chat API error:", err);
    res.status(500).json({ error: err.message || "Failed to generate reply." });
  }
});

app.listen(PORT, () => {
  console.log(`OptiBot Node API running on http://localhost:${PORT} (model: ${MODEL})`);
});
