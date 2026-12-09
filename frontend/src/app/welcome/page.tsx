import Link from "next/link";
import { ArrowRight, CheckCircle2, FileImage, Fingerprint, Globe2, LockKeyhole, MessageSquareText, Shield, ShieldCheck, Sparkles } from "lucide-react";

export const metadata = {
  title: "ScamShield AI — Detect the scam. Understand the threat.",
  description: "Check suspicious messages, website links, and screenshots with private local-first threat analysis.",
};

const features = [
  { icon: MessageSquareText, number: "01", title: "Message analysis", description: "Review SMS, emails, job offers, and payment requests for suspicious wording and social engineering signals.", tag: "NLP + evidence" },
  { icon: Globe2, number: "02", title: "Static link checks", description: "Inspect URL structure and phishing indicators without opening the address or contacting its destination.", tag: "No link visits" },
  { icon: FileImage, number: "03", title: "Screenshot reading", description: "Extract text from a suspicious screenshot, then send that text through the same message analysis engine.", tag: "OCR + message scan" },
];

export default function WelcomePage() {
  return <main className="landing-shell">
    <nav className="landing-nav">
      <Link className="landing-brand" href="/welcome"><span className="brand-mark"><ShieldCheck size={19} /></span><span>ScamShield <b>AI</b></span></Link>
      <div className="landing-nav-links"><a href="#scanners">Scanners</a><a href="#how-it-works">How it works</a><a href="#privacy">Privacy</a></div>
      <div className="landing-actions"><Link className="landing-login" href="/login">Sign in</Link><Link className="landing-cta small-cta" href="/register">Get started <ArrowRight size={13} /></Link></div>
    </nav>

    <section className="landing-hero">
      <div className="hero-copy">
        <div className="landing-kicker"><span /> PERSONAL CYBERSECURITY, MADE CLEAR</div>
        <h1>Pause before you click.<br /><em>Know what to look for.</em></h1>
        <p>ScamShield helps you inspect suspicious messages, links, and screenshots, then explains the signals behind its assessment in plain language.</p>
        <div className="hero-actions"><Link className="landing-cta" href="/register">Start a free scan <ArrowRight size={15} /></Link><Link className="landing-secondary" href="/">Open your workspace <ArrowRight size={14} /></Link></div>
        <div className="hero-assurance"><LockKeyhole size={13} /> Your message text and screenshots are not saved.</div>
      </div>
      <div className="hero-visual" aria-label="ScamShield security report preview">
        <div className="visual-orbit orbit-one" /><div className="visual-orbit orbit-two" />
        <div className="visual-shield"><ShieldCheck size={48} strokeWidth={1.5} /></div>
        <div className="floating-report"><div className="report-top"><span className="report-dot" /><span>SCAN REPORT</span><span className="report-score">72 / 100</span></div><div className="report-title">Suspicious signals found</div><div className="report-line"><span>Urgent language</span><i /></div><div className="report-line"><span>Credential request</span><i /></div><div className="report-line"><span>Sender verified</span><b>Not checked</b></div><div className="report-footer"><CheckCircle2 size={12} /> Review before responding</div></div>
        <div className="visual-note"><Fingerprint size={13} /> Local analysis <span>·</span> No link visits</div>
      </div>
      <div className="hero-bottom"><span>BUILT FOR THE MOMENTS THAT FEEL OFF</span><span><i /> Messages <i /> Websites <i /> Screenshots</span></div>
    </section>

    <section className="landing-section scanners-section" id="scanners">
      <div className="landing-section-head"><div><div className="landing-kicker"><span /> THREE WAYS TO CHECK</div><h2>One calm second opinion.</h2></div><p>Clear evidence and practical next steps help you decide what to do. ScamShield’s score is a triage aid, not a guarantee.</p></div>
      <div className="feature-grid">{features.map(({ icon: Icon, number, title, description, tag }) => <article className="feature-card" key={number}><div className="feature-card-top"><span>{number}</span><div className="feature-icon"><Icon size={17} /></div></div><h3>{title}</h3><p>{description}</p><div className="feature-tag"><Sparkles size={11} />{tag}</div></article>)}</div>
    </section>

    <section className="landing-section how-section" id="how-it-works">
      <div className="how-heading"><div className="landing-kicker"><span /> A SIMPLE, PRIVATE WORKFLOW</div><h2>Check first.<br /><em>Choose your next step.</em></h2><p>Every scan stays focused on the content you provide and the evidence the system can actually see.</p></div>
      <div className="how-steps"><div><span>01</span><h3>Paste or upload</h3><p>Choose a message, a URL, or an image in your ScamShield workspace.</p></div><div><span>02</span><h3>Review the evidence</h3><p>Local models and transparent indicators look for patterns. Submitted links are never fetched.</p></div><div><span>03</span><h3>Decide with context</h3><p>Read the risk level, signals, and suggested next steps. Verify important requests independently.</p></div></div>
    </section>

    <section className="landing-privacy" id="privacy"><div className="privacy-icon"><LockKeyhole size={19} /></div><div><div className="landing-kicker"><span /> PRIVATE BY DESIGN</div><h2>Less stored. More understood.</h2><p>Raw message text and screenshots are discarded after analysis. Scan history stores a one-way digest and the resulting findings. URLs are parsed locally as strings without contacting their destination.</p></div><Link className="privacy-link" href="/">Explore the workspace <ArrowRight size={13} /></Link></section>

    <section className="landing-bottom-cta"><div><div className="landing-kicker"><span /> TAKE A CLOSER LOOK</div><h2>When something feels wrong,<br />check the signals.</h2></div><Link className="landing-cta" href="/register">Create your workspace <ArrowRight size={15} /></Link></section>

    <footer className="landing-footer"><Link className="landing-brand" href="/welcome"><span className="brand-mark"><Shield size={17} /></span><span>ScamShield <b>AI</b></span></Link><span>Security analysis can make mistakes. Verify sensitive requests through a trusted channel.</span><Link href="/">Open workspace</Link></footer>
  </main>;
}
