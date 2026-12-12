import { AbsoluteFill, Audio, Easing, interpolate, Sequence, spring, staticFile, useVideoConfig } from "remotion";
import { Assinatura } from "../Assinatura";
import { jost, mono, spectral } from "../fonts";
import { batida, Corte, ENTRA, Flutua, LinhasFrente, Ritmo, Rotulo, useQuadro, type Entrada } from "./MotionEngaja";

// "Qual tipo de leitor é você?" — motion de tema viral da Linha Editora (1080 × 1920, 40 s).
// Trilha original a 90 BPM (musica/compor.py). Tempos em quadros-base de 120 BPM (tempo = 15,
// compasso = 60), esticados por L = 4/3 no vídeo final.
//   0–120    gancho: a pergunta
//   120–600  tipos 01 a 04, dois compassos cada, com a batida
//   600–720  tipo 05 na pausa da música (a madrugada do "só mais um capítulo")
//   720–900  final: "Qual é você? Comente o número" e a assinatura

const AZUL = "#001F3F", PRATA = "#A8A9AD", OFF = "#F8F8F8";
const W = 1080;
const TEMPO = 15;
const L = 4 / 3;
const q = (n: number) => Math.round(n * L);
export const DURACAO_TIPOS = q(900);
const clamp = { extrapolateLeft: "clamp", extrapolateRight: "clamp" } as const;
const sai = Easing.bezier(0.16, 1, 0.3, 1);

// ── Moldura comum a todos os tipos ──────────────────────────────────────────
const Tipo: React.FC<{ n: number; claro: boolean; titulo: string[]; legenda: string; inicio: number; children: React.ReactNode }> = ({ n, claro, titulo, legenda, inicio, children }) => {
  const f = useQuadro();
  const fundo = claro ? OFF : AZUL, frente = claro ? AZUL : OFF;
  const pulso = batida(inicio + f);
  const num = String(n).padStart(2, "0");
  const tam = titulo.some((t) => t.length > 13) ? 112 : 132;
  return (
    <AbsoluteFill style={{ backgroundColor: fundo, overflow: "hidden" }}>
      {/* número gigante vazado ao fundo, flutuando */}
      <div style={{ position: "absolute", right: -40, top: 150 + Math.sin(f / 30) * 20, fontFamily: jost, fontWeight: 300, fontSize: 760, lineHeight: 1, letterSpacing: -40, color: "transparent", WebkitTextStroke: `2px ${PRATA}`, opacity: 0.35, transform: `scale(${1 + pulso * 0.03})` }}>{num}</div>
      <AbsoluteFill style={{ transform: `scale(${1 + pulso * 0.015})` }}>{children}</AbsoluteFill>
      <div style={{ position: "absolute", left: 80, top: 1110, fontFamily: mono, fontSize: 30, letterSpacing: 10, color: claro ? AZUL : PRATA, opacity: interpolate(f, [2, 10], [0, 1], clamp) }}>TIPO {num}</div>
      {titulo.map((t, i) => (
        <Flutua key={i} texto={t} tam={tam} x={74} y={1170 + i * tam * 1.12} atraso={4 + i * 6} fase={i * 25} italico={i === titulo.length - 1 && titulo.length > 1} cor={frente} corVazado={PRATA} />
      ))}
      <div style={{ position: "absolute", left: 80, top: 1170 + titulo.length * tam * 1.12 + 40, height: 3, width: interpolate(f, [16, 36], [0, 560], { ...clamp, easing: sai }), backgroundColor: frente }} />
      <div style={{ position: "absolute", left: 80, right: 80, top: 1170 + titulo.length * tam * 1.12 + 80, fontFamily: spectral, fontStyle: "italic", fontSize: 54, lineHeight: 1.2, color: claro ? AZUL : PRATA, opacity: interpolate(f, [30, 44], [0, 1], clamp), transform: `translateY(${interpolate(f, [30, 44], [20, 0], { ...clamp, easing: sai })}px)` }}>{legenda}</div>
      <Rotulo texto={`${num} / 05`} cor={frente} />
    </AbsoluteFill>
  );
};

// ── 01 · O que sublinha tudo: o marca-texto passa por todas as linhas ───────
const Sublinha: React.FC = () => {
  const f = useQuadro();
  return (
    <div style={{ position: "absolute", left: 90, top: 260, width: 640, height: 780, backgroundColor: "#fff", boxShadow: "0 30px 80px rgba(0,31,63,0.18)", transform: `rotate(-3deg) translateY(${Math.sin(f / 25) * 10}px)` }}>
      {Array.from({ length: 11 }).map((_, l) => {
        const t = interpolate(f, [8 + l * 4.5, 14 + l * 4.5], [0, 1], { ...clamp, easing: Easing.inOut(Easing.quad) });
        const larg = 520 - ((l * 67) % 150);
        return (
          <div key={l} style={{ position: "absolute", left: 60, top: 80 + l * 60, width: larg, height: 40 }}>
            <div style={{ position: "absolute", left: 0, top: 4, height: 32, width: larg * t, backgroundColor: PRATA, opacity: 0.6, transform: "skewX(-10deg)" }} />
            <div style={{ position: "absolute", left: 0, top: 18, height: 4, width: larg, backgroundColor: AZUL }} />
          </div>
        );
      })}
      {/* o marca-texto */}
      {(() => {
        const l = Math.min(10, Math.max(0, Math.floor((f - 8) / 4.5)));
        const t = interpolate(f, [8 + l * 4.5, 14 + l * 4.5], [0, 1], clamp);
        const larg = 520 - ((l * 67) % 150);
        const fim = f > 8 + 11 * 4.5 + 6;
        return <div style={{ position: "absolute", left: 60 + larg * t - 20, top: 80 + l * 60 - 150, width: 46, height: 190, backgroundColor: AZUL, borderRadius: 6, transform: `rotate(28deg) translateY(${fim ? -40 : 0}px)`, opacity: fim ? 0.0 : 1, boxShadow: "0 10px 30px rgba(0,0,0,0.25)" }}><div style={{ position: "absolute", bottom: -14, left: 6, width: 34, height: 18, backgroundColor: PRATA }} /></div>;
      })()}
    </div>
  );
};

// ── 02 · O que compra mais do que lê: a pilha só cresce ─────────────────────
const Pilha: React.FC = () => {
  const f = useQuadro();
  const { fps } = useVideoConfig();
  const n = 12;
  return (
    <AbsoluteFill>
      <div style={{ position: "absolute", left: 60, right: 60, top: 1040, height: 4, backgroundColor: PRATA }} />
      {Array.from({ length: n }).map((_, i) => {
        const k = spring({ frame: f - 4 - i * 6, fps, config: { damping: 13, stiffness: 160 } });
        const h = 44 + ((i * 29) % 20);
        let y = 1040;
        for (let j = 0; j <= i; j++) y -= 44 + ((j * 29) % 20);
        const w = 420 + ((i * 83) % 200);
        const x = 160 + ((i * 47) % 90) - (i % 2) * 30;
        return (
          <div key={i} style={{ position: "absolute", left: x, top: y - (1 - k) * 900, width: w, height: h - 4, backgroundColor: i % 3 === 1 ? PRATA : i % 3 === 2 ? "#16365a" : OFF, opacity: k > 0.01 ? 1 : 0, transform: `rotate(${(((i * 37) % 7) - 3) * 0.8}deg)`, boxShadow: "0 8px 20px rgba(0,0,0,0.3)" }}>
            <div style={{ position: "absolute", top: "50%", left: 30, width: w * 0.35, height: 3, backgroundColor: i % 3 === 0 ? AZUL : OFF, opacity: 0.6 }} />
          </div>
        );
      })}
    </AbsoluteFill>
  );
};

// ── 03 · O que lê o final primeiro: as páginas voam até o FIM ───────────────
const Final1: React.FC = () => {
  const f = useQuadro();
  const pag = Math.round(interpolate(f, [6, 46], [12, 348], { ...clamp, easing: Easing.in(Easing.quad) }));
  const chegou = f >= 46;
  const fim = spring({ frame: f - 48, fps: 30, config: { damping: 12, stiffness: 130 } });
  return (
    <div style={{ position: "absolute", left: 120, top: 240, width: 620, height: 700 }}>
      {/* páginas virando */}
      {Array.from({ length: 8 }).map((_, i) => {
        const ciclo = ((f * 1.6 + i * 6) % 48) / 48;
        const ang = chegou ? 0 : ciclo * 180;
        return <div key={i} style={{ position: "absolute", inset: 0, backgroundColor: "#fff", border: `2px solid ${PRATA}`, transformOrigin: "0% 50%", transform: `perspective(1600px) rotateY(${-ang}deg)`, opacity: chegou ? 0 : 0.9 - ciclo * 0.6 }} />;
      })}
      <div style={{ position: "absolute", inset: 0, backgroundColor: "#fff", border: `2px solid ${PRATA}`, boxShadow: "0 30px 80px rgba(0,31,63,0.18)", opacity: chegou ? 1 : 0 }}>
        {Array.from({ length: 6 }).map((_, l) => <div key={l} style={{ position: "absolute", left: 60, right: 60 + ((l * 71) % 160), top: 90 + l * 52, height: 4, backgroundColor: PRATA }} />)}
        <div style={{ position: "absolute", left: 0, right: 0, top: 420, textAlign: "center", fontFamily: spectral, fontStyle: "italic", fontSize: 150, color: AZUL, opacity: fim, transform: `scale(${0.6 + fim * 0.4})` }}>Fim.</div>
      </div>
      <div style={{ position: "absolute", left: 0, top: 730, fontFamily: mono, fontSize: 34, letterSpacing: 6, color: AZUL }}>p. {pag} / 348</div>
    </div>
  );
};

// ── 04 · O que nunca devolveu: o livro sai da estante e deixa o vão ─────────
const Emprestado: React.FC = () => {
  const f = useQuadro();
  const sai1 = interpolate(f, [14, 40], [0, 1], { ...clamp, easing: Easing.inOut(Easing.cubic) });
  const LOMB = [0.82, 0.95, 0.74, 1, 0.88, 0.7, 0.93, 0.8];
  return (
    <div style={{ position: "absolute", left: 90, top: 330, width: 900, height: 700 }}>
      <div style={{ position: "absolute", left: -30, right: -30, bottom: -6, height: 6, backgroundColor: PRATA }} />
      {LOMB.map((h, i) => {
        const alvo = i === 4;
        const x = i * 110;
        const ty = alvo ? -sai1 * 900 : 0;
        const tx = alvo ? sai1 * 500 : 0;
        const some = alvo ? interpolate(sai1, [0.6, 1], [1, 0], clamp) : 1;
        return (
          <div key={i}>
            {alvo && <div style={{ position: "absolute", left: x, bottom: 0, width: 90, height: 640 * h, border: `3px dashed ${PRATA}`, opacity: sai1 }} />}
            {alvo && <div style={{ position: "absolute", left: x - 130, top: -40, fontFamily: mono, fontSize: 26, letterSpacing: 4, color: PRATA, whiteSpace: "nowrap", opacity: interpolate(f, [44, 56], [0, 1], clamp) }}>EMPRESTADO EM 2019</div>}
            <div style={{ position: "absolute", left: x, bottom: 0, width: 90, height: 640 * h, backgroundColor: alvo ? OFF : i % 3 === 1 ? PRATA : "#16365a", opacity: some, transform: `translate(${tx}px, ${ty}px) rotate(${alvo ? sai1 * 25 : 0}deg)`, boxShadow: "0 20px 50px rgba(0,0,0,0.35)" }}>
              <div style={{ position: "absolute", top: 30, left: 14, right: 14, height: 3, backgroundColor: alvo ? AZUL : OFF, opacity: 0.5 }} />
              <div style={{ position: "absolute", bottom: 30, left: 14, right: 14, height: 3, backgroundColor: alvo ? AZUL : OFF, opacity: 0.5 }} />
            </div>
          </div>
        );
      })}
    </div>
  );
};

// ── 05 · Só mais um capítulo: o relógio corre a madrugada ───────────────────
const Madrugada: React.FC = () => {
  const f = useQuadro();
  const min = Math.round(interpolate(f, [10, 90], [23 * 60 + 47, 26 * 60 + 13], { ...clamp, easing: Easing.inOut(Easing.quad) }));
  const hh = String(Math.floor(min / 60) % 24).padStart(2, "0"), mm = String(min % 60).padStart(2, "0");
  const lua = interpolate(f, [0, 120], [0, -60], clamp);
  return (
    <>
      {Array.from({ length: 26 }).map((_, i) => (
        <div key={i} style={{ position: "absolute", left: (i * 211) % W, top: 60 + ((i * 137) % 900), width: 4, height: 4, borderRadius: 2, backgroundColor: OFF, opacity: 0.2 + 0.4 * Math.abs(Math.sin((f + i * 13) / 18)) }} />
      ))}
      <div style={{ position: "absolute", left: 640, top: 250 + lua, width: 220, height: 220, borderRadius: 110, boxShadow: `-40px 30px 0 0 ${OFF}`, transform: "rotate(-20deg)" }} />
      <div style={{ position: "absolute", left: 80, top: 560, fontFamily: mono, fontSize: 230, letterSpacing: -6, color: OFF }}>{hh}<span style={{ opacity: Math.floor(f / 15) % 2 ? 0.25 : 1 }}>:</span>{mm}</div>
      <div style={{ position: "absolute", left: 86, top: 830, fontFamily: mono, fontSize: 28, letterSpacing: 8, color: PRATA }}>CAPÍTULO {Math.round(interpolate(f, [10, 90], [7, 15], clamp))}</div>
    </>
  );
};

const TIPOS: { titulo: string[]; legenda: string; claro: boolean; entrada: Entrada; C: React.FC }[] = [
  { titulo: ["O que", "sublinha tudo."], legenda: "Nenhuma frase escapa da caneta.", claro: true, entrada: "linha", C: Sublinha },
  { titulo: ["O que compra", "mais do que lê."], legenda: "A pilha só cresce. E tudo bem.", claro: false, entrada: "fatias", C: Pilha },
  { titulo: ["O que lê", "o final primeiro."], legenda: "Só para saber se vale a pena.", claro: true, entrada: "desliza", C: Final1 },
  { titulo: ["O que nunca", "devolveu o livro."], legenda: "Ainda está aí na sua estante, né?", claro: false, entrada: "abre", C: Emprestado },
  { titulo: ["O do “só mais", "um capítulo”."], legenda: "E, de repente, são duas da manhã.", claro: false, entrada: "zoom", C: Madrugada },
];

// ── Gancho ──────────────────────────────────────────────────────────────────
const Gancho: React.FC = () => {
  const f = useQuadro();
  const risco = interpolate(f, [96, 116], [0, 1], { ...clamp, easing: Easing.in(Easing.cubic) });
  const clarao = interpolate(f, [112, 120], [0, 1], clamp);
  return (
    <AbsoluteFill style={{ backgroundColor: AZUL }}>
      {/* os números dos tipos passam ao fundo, em profundidade */}
      {["01", "02", "03", "04", "05"].map((n, i) => (
        <div key={n} style={{ position: "absolute", left: (i * 230) % 900 - 60, top: ((i * 410) % 1500) - 60 - f * (1 + i * 0.4), fontFamily: jost, fontWeight: 300, fontSize: 300 + i * 60, lineHeight: 1, color: "transparent", WebkitTextStroke: `2px ${PRATA}`, opacity: 0.12 + i * 0.03 }}>{n}</div>
      ))}
      <LinhasFrente n={8} vel={1.2} opacidade={0.3} />
      <div style={{ position: "absolute", left: 80, top: 470, fontFamily: mono, fontSize: 30, letterSpacing: 10, color: PRATA, opacity: interpolate(f, [4, 14], [0, 1], clamp) }}>TESTE RÁPIDO · 5 TIPOS</div>
      <Flutua texto="Qual tipo" tam={210} x={70} y={580} />
      <Flutua texto="de leitor" tam={210} x={120} y={800} atraso={TEMPO} fase={20} italico />
      <Flutua texto="é você?" tam={230} x={70} y={1030} atraso={TEMPO * 2} fase={40} />
      <div style={{ position: "absolute", left: 80, top: 1330, fontFamily: mono, fontSize: 30, letterSpacing: 8, color: OFF, opacity: interpolate(f, [60, 72], [0, 1], clamp) }}>GUARDE O NÚMERO →</div>
      <div style={{ position: "absolute", left: 0, top: 1500, height: 6, width: W * risco, backgroundColor: OFF }} />
      <AbsoluteFill style={{ backgroundColor: OFF, opacity: clarao }} />
    </AbsoluteFill>
  );
};

// ── Final ───────────────────────────────────────────────────────────────────
const Fecho: React.FC = () => {
  const f = useQuadro();
  const { fps } = useVideoConfig();
  const pulso = batida(720 + f);
  const entra = spring({ frame: f - 70, fps, config: { damping: 15, stiffness: 110 } });
  return (
    <AbsoluteFill style={{ backgroundColor: AZUL }}>
      {Array.from({ length: 18 }).map((_, i) => {
        const k = spring({ frame: f - i * 1.5, fps, config: { damping: 12, stiffness: 140 } });
        const h = (240 + ((i * 131) % 400)) * k * (1 + pulso * 0.15);
        return <div key={i} style={{ position: "absolute", left: 30 + i * 58, bottom: 0, width: i % 4 === 0 ? 10 : 4, height: h, backgroundColor: i % 4 === 0 ? OFF : PRATA, opacity: 0.22 }} />;
      })}
      {/* os cinco números em fila, cada um pulsando na batida */}
      <div style={{ position: "absolute", left: 80, right: 80, top: 260, display: "flex", justifyContent: "space-between" }}>
        {[1, 2, 3, 4, 5].map((n, i) => {
          const k = spring({ frame: f - 4 - i * 4, fps, config: { damping: 11, stiffness: 150 } });
          return <div key={n} style={{ width: 150, height: 150, border: `2px solid ${PRATA}`, display: "flex", alignItems: "center", justifyContent: "center", fontFamily: jost, fontWeight: 300, fontSize: 84, color: OFF, opacity: k, transform: `translateY(${(1 - k) * 80}px) scale(${1 + (batida(720 + f + i * 4) * 0.06)})` }}>{String(n).padStart(2, "0")}</div>;
        })}
      </div>
      <Flutua texto="Qual é" tam={190} x={80} y={540} atraso={10} />
      <Flutua texto="você?" tam={210} x={80} y={740} atraso={10 + TEMPO} fase={25} italico />
      <div style={{ position: "absolute", left: 80, top: 1010, fontFamily: mono, fontSize: 36, letterSpacing: 10, color: OFF, opacity: interpolate(f, [40, 52], [0, 1], clamp) }}>COMENTE O NÚMERO ↓</div>
      <div style={{ position: "absolute", left: 80, right: 80, top: 1080, fontFamily: spectral, fontStyle: "italic", fontSize: 56, color: PRATA, opacity: interpolate(f, [52, 64], [0, 1], clamp) }}>e marque quem é cada um.</div>
      <div style={{ position: "absolute", left: 0, right: 0, top: 1290, display: "flex", justifyContent: "center", transform: `scale(${0.85 + entra * 0.15})`, opacity: entra }}>
        <Assinatura escala={0.95} cor={OFF} corPrata={PRATA} inicio={0} />
      </div>
      <div style={{ position: "absolute", left: 80, right: 80, bottom: 170, borderTop: `2px solid ${PRATA}`, paddingTop: 26, fontFamily: mono, fontSize: 28, letterSpacing: 7, color: OFF, opacity: interpolate(f, [90, 105], [0, 1], clamp) }}>
        LINHAEDITORA.COM.BR
      </div>
      <AbsoluteFill style={{ backgroundColor: OFF, opacity: interpolate(f, [0, 8], [0.9, 0], clamp) }} />
    </AbsoluteFill>
  );
};

export const MotionTiposLeitor: React.FC = () => (
  <Ritmo.Provider value={L}>
    <AbsoluteFill style={{ backgroundColor: AZUL }}>
      <Audio src={staticFile("musica-institucional-90bpm.wav")} volume={(f) => interpolate(f, [DURACAO_TIPOS - 60, DURACAO_TIPOS], [1, 0], clamp)} />
      <Sequence durationInFrames={q(120)}><Gancho /></Sequence>
      {TIPOS.map((t, i) => {
        const inicio = 120 + i * 120;
        return (
          <Sequence key={i} from={q(inicio)} durationInFrames={q(120 + ENTRA)}>
            <Corte tipo={t.entrada}>
              <Tipo n={i + 1} claro={t.claro} titulo={t.titulo} legenda={t.legenda} inicio={inicio}><t.C /></Tipo>
            </Corte>
          </Sequence>
        );
      })}
      <Sequence from={q(720)} durationInFrames={DURACAO_TIPOS - q(720)}><Fecho /></Sequence>
    </AbsoluteFill>
  </Ritmo.Provider>
);
