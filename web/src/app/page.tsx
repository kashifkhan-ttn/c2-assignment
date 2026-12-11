"use client";

import { FormEvent, useRef, useState } from "react";

type Message = {
  role: "user" | "assistant";
  content: string;
  citations?: string[];
};

type AskResponse = {
  answer: string;
  citations: string[];
};

const suggestions = [
  "How do I report a lost laptop?",
  "What are the office hours?",
  "How much is the home office stipend?",
];

function BrandMark() {
  return (
    <div className="brand-mark" aria-hidden="true">
      <svg viewBox="0 0 32 32" fill="none">
        <path
          d="M16 3.5 26 7v7.1c0 6.5-4 11.6-10 14.4-6-2.8-10-7.9-10-14.4V7l10-3.5Z"
          stroke="currentColor"
          strokeWidth="1.8"
        />
        <path
          d="m11.5 15.8 3 3 6-6.3"
          stroke="currentColor"
          strokeWidth="1.8"
          strokeLinecap="round"
          strokeLinejoin="round"
        />
      </svg>
    </div>
  );
}

function Sparkle() {
  return (
    <svg viewBox="0 0 24 24" fill="none" aria-hidden="true">
      <path
        d="M12 2.8 14.1 9l6.1 2.1-6.1 2.1-2.1 6.1-2.1-6.1L3.8 11l6.1-2.1L12 2.8Z"
        stroke="currentColor"
        strokeWidth="1.5"
        strokeLinejoin="round"
      />
      <path
        d="m19.2 15.7.9 2.5 2.5.9-2.5.8-.9 2.6-.8-2.6-2.6-.8 2.6-.9.8-2.5Z"
        fill="currentColor"
      />
    </svg>
  );
}

export default function Home() {
  const [keyDraft, setKeyDraft] = useState("");
  const [apiKey, setApiKey] = useState("");
  const [messages, setMessages] = useState<Message[]>([]);
  const [question, setQuestion] = useState("");
  const [busy, setBusy] = useState(false);
  const [keyError, setKeyError] = useState("");
  const [requestError, setRequestError] = useState("");
  const conversationRef = useRef<HTMLDivElement>(null);

  function connectKey(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const nextKey = keyDraft.trim();
    if (!nextKey) {
      setKeyError("Enter an API key to connect.");
      return;
    }

    setApiKey(nextKey);
    setKeyDraft("");
    setMessages([]);
    setKeyError("");
    setRequestError("");
  }

  function disconnectKey() {
    setApiKey("");
    setMessages([]);
    setRequestError("");
    setKeyError("");
  }

  async function ask(rawQuestion: string) {
    const prompt = rawQuestion.trim();
    if (!prompt || busy) return;
    if (!apiKey) {
      setRequestError("Connect with your API key before asking a question.");
      return;
    }

    setMessages((current) => [...current, { role: "user", content: prompt }]);
    setQuestion("");
    setBusy(true);
    setRequestError("");

    try {
      const response = await fetch("/api/ask", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ question: prompt, apiKey }),
      });
      const payload = (await response.json()) as AskResponse & { error?: string };

      if (response.status === 401) {
        setRequestError("That API key was rejected. Check it and connect again.");
        setApiKey("");
        setMessages([]);
        return;
      }
      if (!response.ok) {
        throw new Error(payload.error || "The knowledge service could not answer.");
      }
      if (typeof payload.answer !== "string" || !Array.isArray(payload.citations)) {
        throw new Error("The knowledge service returned an unexpected response.");
      }

      setMessages((current) => [
        ...current,
        { role: "assistant", content: payload.answer, citations: payload.citations },
      ]);
      requestAnimationFrame(() => {
        conversationRef.current?.scrollTo({
          top: conversationRef.current.scrollHeight,
          behavior: "smooth",
        });
      });
    } catch (error) {
      setRequestError(
        error instanceof Error ? error.message : "The knowledge service is unavailable.",
      );
    } finally {
      setBusy(false);
    }
  }

  function submitQuestion(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    void ask(question);
  }

  return (
    <main className="app-shell">
      <aside className="sidebar">
        <div className="brand">
          <BrandMark />
          <div>
            <p className="brand-name">Northstar</p>
            <p className="brand-caption">KNOWLEDGE DESK</p>
          </div>
        </div>

        <button
          className="new-chat-button"
          type="button"
          onClick={() => {
            setMessages([]);
            setRequestError("");
          }}
        >
          <span aria-hidden="true">＋</span>
          New conversation
        </button>

        <div className="sidebar-section">
          <p className="section-label">YOUR WORKSPACE</p>
          <div className="workspace-card">
            <span className="workspace-icon" aria-hidden="true">
              <svg viewBox="0 0 20 20" fill="none">
                <path
                  d="M3 5.2h5l1.5 1.6H17v8H3v-9.6Z"
                  stroke="currentColor"
                  strokeWidth="1.4"
                  strokeLinejoin="round"
                />
              </svg>
            </span>
            <span>
              <strong>Company handbook</strong>
              <small>Policies &amp; team guides</small>
            </span>
            <span className="source-count">LIVE</span>
          </div>
        </div>

        <div className="sidebar-spacer" />

        <section className="access-card" aria-labelledby="access-heading">
          <div className="access-heading">
            <span className="access-icon" aria-hidden="true">
              <svg viewBox="0 0 20 20" fill="none">
                <rect
                  x="4"
                  y="8.5"
                  width="12"
                  height="8"
                  rx="1.8"
                  stroke="currentColor"
                  strokeWidth="1.4"
                />
                <path
                  d="M6.5 8.5V6.2a3.5 3.5 0 0 1 7 0v2.3"
                  stroke="currentColor"
                  strokeWidth="1.4"
                  strokeLinecap="round"
                />
              </svg>
            </span>
            <div>
              <h2 id="access-heading">Secure access</h2>
              <p>{apiKey ? "API key ready to use" : "Connect with your API key"}</p>
            </div>
            <span className={`connection-dot${apiKey ? " is-connected" : ""}`} />
          </div>

          {apiKey ? (
            <div className="connected-state">
              <p>Your key controls which documents you can access.</p>
              <button type="button" className="text-button" onClick={disconnectKey}>
                Disconnect key
              </button>
            </div>
          ) : (
            <form className="key-form" onSubmit={connectKey}>
              <label className="sr-only" htmlFor="api-key">
                API key
              </label>
              <input
                id="api-key"
                type="password"
                autoComplete="off"
                placeholder="Paste your API key"
                value={keyDraft}
                onChange={(event) => {
                  setKeyDraft(event.target.value);
                  setKeyError("");
                }}
              />
              <button type="submit" className="connect-button">
                Connect
              </button>
              {keyError && <p className="inline-error">{keyError}</p>}
            </form>
          )}
          <p className="privacy-note">
            Key stays in this tab and is never saved.
          </p>
        </section>

        <div className="sidebar-footer">
          <span className="footer-avatar">N</span>
          <div>
            <strong>Knowledge assistant</strong>
            <small>Private company workspace</small>
          </div>
          <span className="more-button" aria-hidden="true">•••</span>
        </div>
      </aside>

      <section className="main-panel">
        <header className="topbar">
          <div className="breadcrumb">
            <span>Workspace</span>
            <span className="breadcrumb-divider">/</span>
            <strong>Ask a question</strong>
          </div>
          <div className="topbar-right">
            <span className="privacy-pill">
              <span className="tiny-shield" aria-hidden="true">◆</span>
              Private by design
            </span>
            <span className="topbar-divider" />
            <span className="user-avatar" aria-label="User">U</span>
          </div>
        </header>

        <div className="conversation" ref={conversationRef} aria-live="polite">
          {messages.length === 0 ? (
            <div className="welcome">
              <div className="welcome-icon">
                <Sparkle />
              </div>
              <p className="eyebrow">YOUR COMPANY, AT YOUR FINGERTIPS</p>
              <h1>
                Good questions deserve
                <br />
                <span>clear answers.</span>
              </h1>
              <p className="welcome-copy">
                Ask about company policies, benefits, and everyday work.
                Answers are grounded in your team&apos;s approved documents.
              </p>
              <div className="suggestion-list" aria-label="Suggested questions">
                {suggestions.map((suggestion) => (
                  <button
                    className="suggestion"
                    key={suggestion}
                    type="button"
                    onClick={() => void ask(suggestion)}
                    disabled={busy || !apiKey}
                  >
                    <span>{suggestion}</span>
                    <span className="suggestion-arrow" aria-hidden="true">↗</span>
                  </button>
                ))}
              </div>
              {!apiKey && (
                <p className="connect-hint">
                  Connect your API key in the sidebar to start a conversation.
                </p>
              )}
            </div>
          ) : (
            <div className="message-list">
              {messages.map((message, index) => (
                <article className={`message-row ${message.role}`} key={`${index}-${message.role}`}>
                  <span className={`message-avatar ${message.role}`} aria-hidden="true">
                    {message.role === "assistant" ? <BrandMark /> : "U"}
                  </span>
                  <div className="message-content">
                    <p className="message-author">
                      {message.role === "assistant" ? "Knowledge assistant" : "You"}
                    </p>
                    <p className="message-text">{message.content}</p>
                    {message.citations && message.citations.length > 0 && (
                      <div className="citation-list" aria-label="Sources">
                        <span className="citation-label">SOURCES</span>
                        {message.citations.map((citation) => (
                          <span className="citation-chip" key={citation}>
                            <span aria-hidden="true">↗</span>
                            {citation}
                          </span>
                        ))}
                      </div>
                    )}
                  </div>
                </article>
              ))}
              {busy && (
                <div className="message-row assistant" role="status">
                  <span className="message-avatar assistant"><BrandMark /></span>
                  <div className="message-content">
                    <p className="message-author">Knowledge assistant</p>
                    <p className="thinking"><span /> Finding a grounded answer…</p>
                  </div>
                </div>
              )}
            </div>
          )}
        </div>

        <div className="composer-wrap">
          {requestError && <p className="request-error" role="alert">{requestError}</p>}
          <form className="composer" onSubmit={submitQuestion}>
            <label className="sr-only" htmlFor="question">
              Ask a question
            </label>
            <textarea
              id="question"
              rows={1}
              placeholder="Ask anything about your workplace…"
              value={question}
              onChange={(event) => setQuestion(event.target.value)}
              onKeyDown={(event) => {
                if (event.key === "Enter" && !event.shiftKey) {
                  event.preventDefault();
                  void ask(question);
                }
              }}
              disabled={!apiKey || busy}
            />
            <div className="composer-footer">
              <span className="composer-note">
                <span className="composer-lock" aria-hidden="true">⌑</span>
                Answers use documents you&apos;re allowed to see
              </span>
              <button
                className="send-button"
                type="submit"
                disabled={!apiKey || busy || !question.trim()}
                aria-label="Send question"
              >
                {busy ? (
                  <span className="send-spinner" aria-hidden="true" />
                ) : (
                  <svg viewBox="0 0 20 20" fill="none" aria-hidden="true">
                    <path
                      d="M10 15.8V4.2m0 0L5.5 8.7M10 4.2l4.5 4.5"
                      stroke="currentColor"
                      strokeWidth="1.7"
                      strokeLinecap="round"
                      strokeLinejoin="round"
                    />
                  </svg>
                )}
              </button>
            </div>
          </form>
          <p className="disclaimer">
            AI can make mistakes. Check cited sources for important decisions.
          </p>
        </div>
      </section>
    </main>
  );
}
