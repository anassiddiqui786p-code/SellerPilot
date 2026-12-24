import React, { useState, useEffect } from "react";
import { api } from "../services/api";
import type { AdvisorAskResponse, ActionableRecommendation } from "../types/advisor";
import { Button } from "../components/ui/Button";
import { Badge } from "../components/ui/Badge";
import {
  Bot,
  Send,
  Sparkles,
  HelpCircle,
  ShieldAlert,
  ArrowRight,
  RefreshCw,
} from "lucide-react";

const CORE_QUESTIONS = [
  "What products should we purchase and sell?",
  "What is the competitor doing, and at what price?",
  "How should our catalogue be titled, described, tagged, and presented?",
  "What price gives us the best balance of margin and order volume?",
  "Are we actually making a profit after returns, RTO, and ad spend?",
  "Which sizes, colors, and multipacks generate the highest net profit?",
  "Why are customer returns occurring, and what specific action will reduce them?",
  "When should we reorder fabric, elastic, and packaging materials to prevent stockouts?",
  "How much money has Meesho actually settled into our bank account versus our expected payout?",
  "Which keywords are gaining search volume and should be added to our catalogue?",
  "What are the top 3 actions I should take this week to increase my profit?",
];

interface ChatMessage {
  id: string;
  sender: "user" | "advisor";
  text: string;
  data?: AdvisorAskResponse;
  timestamp: string;
}

export const AdvisorPage: React.FC = () => {
  const [activeView, setActiveView] = useState<"chat" | "recommendations">("chat");
  const [questionInput, setQuestionInput] = useState<string>("");
  const [asking, setAsking] = useState<boolean>(false);
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [recommendations, setRecommendations] = useState<ActionableRecommendation[]>([]);
  const [loadingRecs, setLoadingRecs] = useState<boolean>(false);
  const period = "30d";

  // Load recommendations on mount
  useEffect(() => {
    loadRecommendations();
  }, []);

  const loadRecommendations = async () => {
    setLoadingRecs(true);
    try {
      const res = await api.getAdvisorRecommendations();
      setRecommendations(res.recommendations);
    } catch (err) {
      console.error("Failed to load advisor recommendations", err);
    } finally {
      setLoadingRecs(false);
    }
  };

  const handleAsk = async (queryText?: string) => {
    const q = queryText || questionInput.trim();
    if (!q || asking) return;

    const userMsg: ChatMessage = {
      id: Math.random().toString(36).substring(7),
      sender: "user",
      text: q,
      timestamp: new Date().toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" }),
    };

    setMessages((prev) => [...prev, userMsg]);
    setQuestionInput("");
    setAsking(true);

    try {
      const res = await api.askAdvisor(q, period);
      const advisorMsg: ChatMessage = {
        id: Math.random().toString(36).substring(7),
        sender: "advisor",
        text: res.answer,
        data: res,
        timestamp: new Date().toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" }),
      };
      setMessages((prev) => [...prev, advisorMsg]);
    } catch (err: any) {
      const errorMsg: ChatMessage = {
        id: Math.random().toString(36).substring(7),
        sender: "advisor",
        text: `Error querying advisor: ${err.message || "Failed to reach backend intelligence service."}`,
        timestamp: new Date().toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" }),
      };
      setMessages((prev) => [...prev, errorMsg]);
    } finally {
      setAsking(false);
    }
  };

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <div className="flex items-center gap-2">
            <h1 className="text-2xl font-bold tracking-tight text-slate-900">
              AI Business Advisor
            </h1>
            <Badge variant="info">Grounded Intel</Badge>
          </div>
          <p className="text-sm text-slate-500 mt-1">
            Deterministic and LLM-powered intelligence grounded strictly in your local SQLite sales, pricing, and catalog data.
          </p>
        </div>

        {/* View Switcher */}
        <div className="flex items-center gap-2">
          <div className="flex bg-slate-100 p-1 rounded-lg border border-slate-200">
            <button
              onClick={() => setActiveView("chat")}
              className={`px-3 py-1.5 text-xs font-semibold rounded-md transition-all ${
                activeView === "chat" ? "bg-white text-slate-900 shadow-xs" : "text-slate-600 hover:text-slate-900"
              }`}
            >
              Interactive Consultation
            </button>
            <button
              onClick={() => setActiveView("recommendations")}
              className={`px-3 py-1.5 text-xs font-semibold rounded-md transition-all ${
                activeView === "recommendations" ? "bg-white text-slate-900 shadow-xs" : "text-slate-600 hover:text-slate-900"
              }`}
            >
              Strategic Recommendations ({recommendations.length})
            </button>
          </div>
        </div>
      </div>

      {/* Safety Constraints Banner */}
      <div className="p-3.5 bg-slate-50 border border-slate-200 rounded-xl text-xs text-slate-600 flex items-center justify-between">
        <div className="flex items-center gap-2">
          <ShieldAlert className="h-4 w-4 text-blue-600 shrink-0" />
          <span>
            <strong>Safety Constraint:</strong> AI operates strictly in advisory mode. Price updates, catalog edits, and purchase orders require human review.
          </span>
        </div>
        <Badge variant="neutral" className="text-[10px]">Non-Destructive</Badge>
      </div>

      {activeView === "chat" ? (
        <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
          {/* Main Chat Panel */}
          <div className="lg:col-span-2 bg-white rounded-xl border border-slate-200 shadow-xs flex flex-col h-[650px] overflow-hidden">
            {/* Messages Scroll Area */}
            <div className="flex-1 overflow-y-auto p-5 space-y-4">
              {messages.length === 0 ? (
                <div className="h-full flex flex-col items-center justify-center text-center p-8 text-slate-400">
                  <div className="h-14 w-14 rounded-2xl bg-blue-50 text-blue-600 flex items-center justify-center mb-3">
                    <Bot className="h-7 w-7" />
                  </div>
                  <h3 className="text-base font-semibold text-slate-700">What would you like to investigate?</h3>
                  <p className="text-xs text-slate-500 max-w-sm mt-1">
                    Select one of the 11 key business question chips on the right or type your own question below.
                  </p>
                </div>
              ) : (
                messages.map((m) => (
                  <div
                    key={m.id}
                    className={`flex flex-col ${m.sender === "user" ? "items-end" : "items-start"}`}
                  >
                    <div
                      className={`max-w-[85%] rounded-2xl p-4 text-xs leading-relaxed shadow-2xs ${
                        m.sender === "user"
                          ? "bg-blue-600 text-white rounded-br-xs"
                          : "bg-slate-50 border border-slate-200 text-slate-800 rounded-bl-xs"
                      }`}
                    >
                      {/* Message Content */}
                      <div className="whitespace-pre-line">{m.text}</div>

                      {/* Grounded Supporting Figures Card */}
                      {m.data?.supporting_figures && Object.keys(m.data.supporting_figures).length > 0 && (
                        <div className="mt-3 pt-3 border-t border-slate-200/60 bg-white/70 p-2.5 rounded-lg text-[11px] text-slate-700 space-y-1.5">
                          <div className="flex items-center justify-between">
                            <span className="font-bold text-slate-900 uppercase tracking-wider text-[10px]">
                              Ground Truth Figures ({m.data.data_period})
                            </span>
                            <Badge
                              variant={
                                m.data.confidence_level === "HIGH"
                                  ? "success"
                                  : m.data.confidence_level === "MEDIUM"
                                  ? "warning"
                                  : "neutral"
                              }
                              className="text-[9px]"
                            >
                              {m.data.confidence_level} CONFIDENCE
                            </Badge>
                          </div>
                          <div className="grid grid-cols-2 gap-2 mt-1">
                            {Object.entries(m.data.supporting_figures).map(([k, v]) => (
                              <div key={k} className="bg-slate-50 p-1.5 rounded border border-slate-200">
                                <span className="text-[10px] text-slate-500 block truncate">{k.replace(/_/g, " ")}</span>
                                <span className="font-semibold text-slate-900">
                                  {typeof v === "number" ? (k.includes("rate") ? `${v}%` : `₹${v}`) : String(v)}
                                </span>
                              </div>
                            ))}
                          </div>
                        </div>
                      )}

                      {/* Missing Information Notice */}
                      {m.data?.missing_information && (
                        <div className="mt-2 text-[10px] text-amber-700 bg-amber-50 p-1.5 rounded border border-amber-200 flex items-center gap-1.5">
                          <HelpCircle className="h-3.5 w-3.5 shrink-0" />
                          <span>{m.data.missing_information}</span>
                        </div>
                      )}

                      {/* Suggested Next Action */}
                      {m.data?.suggested_next_action && (
                        <div className="mt-2.5 flex items-center justify-between text-[11px] font-medium text-blue-900 bg-blue-50/70 p-2 rounded border border-blue-200">
                          <span>
                            <strong>Suggested Next Action:</strong> {m.data.suggested_next_action}
                          </span>
                        </div>
                      )}
                    </div>
                    <span className="text-[10px] text-slate-400 mt-1 px-1">{m.timestamp}</span>
                  </div>
                ))
              )}
            </div>

            {/* Input Bar */}
            <div className="p-3 border-t border-slate-200 bg-slate-50/70 flex items-center gap-2">
              <input
                type="text"
                value={questionInput}
                onChange={(e) => setQuestionInput(e.target.value)}
                onKeyDown={(e) => e.key === "Enter" && handleAsk()}
                placeholder="Ask SellerPilot business intelligence assistant..."
                className="flex-1 bg-white border border-slate-300 rounded-lg px-3.5 py-2 text-xs text-slate-900 focus:outline-none focus:ring-2 focus:ring-blue-500"
              />
              <Button
                variant="primary"
                size="sm"
                onClick={() => handleAsk()}
                disabled={asking || !questionInput.trim()}
              >
                <Send className="h-4 w-4" />
              </Button>
            </div>
          </div>

          {/* 11 Business Question Chips Panel */}
          <div className="bg-white rounded-xl border border-slate-200 p-5 shadow-xs flex flex-col h-[650px]">
            <div className="flex items-center gap-2 border-b border-slate-100 pb-3 mb-3">
              <Sparkles className="h-4 w-4 text-amber-500" />
              <h3 className="font-bold text-xs uppercase tracking-wider text-slate-700">
                11 Core Business Questions
              </h3>
            </div>
            <p className="text-[11px] text-slate-500 mb-3">
              Click any question to get answers calculated from live database metrics.
            </p>
            <div className="flex-1 overflow-y-auto space-y-2 pr-1">
              {CORE_QUESTIONS.map((q, idx) => (
                <button
                  key={idx}
                  onClick={() => handleAsk(q)}
                  className="w-full text-left p-2.5 rounded-lg border border-slate-200 hover:border-blue-400 hover:bg-blue-50/50 text-xs text-slate-800 transition-all flex items-start gap-2 group"
                >
                  <span className="font-bold text-blue-600 text-[11px] mt-0.5">{idx + 1}.</span>
                  <span className="flex-1 leading-snug">{q}</span>
                  <ArrowRight className="h-3.5 w-3.5 text-slate-300 group-hover:text-blue-600 transition-all mt-0.5 shrink-0" />
                </button>
              ))}
            </div>
          </div>
        </div>
      ) : (
        /* Strategic Recommendations Grid (7 Attributes) */
        <div className="space-y-4">
          <div className="flex items-center justify-between">
            <h3 className="text-base font-bold text-slate-900">
              Evaluated Actionable Recommendations
            </h3>
            <Button variant="secondary" size="sm" onClick={loadRecommendations} disabled={loadingRecs}>
              <RefreshCw className="h-3.5 w-3.5 mr-1.5" /> Re-evaluate Strategy
            </Button>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            {recommendations.map((rec, i) => (
              <div
                key={i}
                className="bg-white p-5 rounded-xl border border-slate-200 shadow-xs flex flex-col justify-between space-y-4"
              >
                <div className="space-y-2.5">
                  <div className="flex items-center justify-between">
                    <Badge
                      variant={
                        rec.category === "Pricing"
                          ? "info"
                          : rec.category === "Inventory"
                          ? "warning"
                          : rec.category === "Catalogue"
                          ? "neutral"
                          : rec.category === "Product Quality"
                          ? "danger"
                          : "success"
                      }
                    >
                      {rec.category}
                    </Badge>
                    <span className="text-[11px] font-medium text-slate-400">{rec.data_period}</span>
                  </div>

                  <h4 className="font-bold text-sm text-slate-900 leading-snug">
                    {rec.recommendation}
                  </h4>

                  <p className="text-xs text-slate-600 leading-relaxed">
                    <strong>Reason:</strong> {rec.reason}
                  </p>

                  {/* Supporting Figures */}
                  {rec.supporting_figures && (
                    <div className="bg-slate-50 p-2.5 rounded-lg border border-slate-200 text-[11px] space-y-1">
                      <span className="font-semibold text-slate-700 block text-[10px] uppercase tracking-wider">
                        Supporting Metrics:
                      </span>
                      <div className="grid grid-cols-2 gap-2">
                        {Object.entries(rec.supporting_figures).map(([k, v]) => (
                          <div key={k} className="flex justify-between">
                            <span className="text-slate-500">{k.replace(/_/g, " ")}:</span>
                            <span className="font-bold text-slate-800">
                              {typeof v === "number" ? (k.includes("rate") ? `${v}%` : `₹${v}`) : String(v)}
                            </span>
                          </div>
                        ))}
                      </div>
                    </div>
                  )}
                </div>

                <div className="pt-3 border-t border-slate-100 flex items-center justify-between">
                  <div className="flex items-center gap-1.5">
                    <Badge variant={rec.confidence_level === "HIGH" ? "success" : "warning"} className="text-[10px]">
                      {rec.confidence_level} Confidence
                    </Badge>
                  </div>
                  <div className="text-xs text-blue-700 font-semibold flex items-center gap-1">
                    Action: {rec.suggested_next_action}
                  </div>
                </div>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
};
