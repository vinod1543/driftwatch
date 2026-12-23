// Public page shown before sign-in: what DriftWatch is and why it helps.
import { go } from "./ui";

export function Landing({ setupRequired }: { setupRequired: boolean }) {
  const start = () => go(setupRequired ? "/setup" : "/signin");
  return <div className="landing">
    <header className="landing-nav">
      <a className="brand-dark" href="#/"><span className="brand-mark">D</span> DriftWatch</a>
      <nav aria-label="Landing"><a href="#how">How it works</a><a href="#answers">The three answers</a><a href="#trust">Trust &amp; privacy</a></nav>
      <button onClick={start}>{setupRequired ? "Get started" : "Sign in"}</button>
    </header>

    <section className="hero">
      <div className="hero-text">
        <span className="kicker">Architecture decision monitoring</span>
        <h1>Know when your architecture decisions stop being true.</h1>
        <p>Every technical decision rests on assumptions, such as “we will never get more than 100 requests per second”. Teams write them down once and forget them. DriftWatch reads your decision records, watches your live system, and tells you the moment an assumption breaks.</p>
        <div className="hero-cta"><button className="btn-lg" onClick={start}>{setupRequired ? "Create your account" : "Sign in to your workspace"}</button><a className="btn-ghost" href="#how">See how it works</a></div>
      </div>
      <div className="hero-demo" aria-label="Example of what DriftWatch shows">
        <div className="demo-card"><span className="pill pill-holding">✓ Still true</span><p>Checkout stays under 2 seconds for 95% of users</p><small>Highest today: 1.2 s</small></div>
        <div className="demo-card demo-alert"><span className="pill pill-broken">✕ Broken</span><p>Front-end traffic stays under 100 requests/second</p><small>Seen: 200 req/s for 5 minutes → review ADR-001</small></div>
        <div className="demo-card"><span className="pill pill-unsure">? Can't tell</span><p>Error rate stays below 1%</p><small>Measurements stopped 12 minutes ago</small></div>
      </div>
    </section>

    <section className="landing-section" id="how">
      <h2>How it works, in four steps</h2>
      <ol className="steps">
        <li><span className="step-n">1</span><h3>Connect your decisions</h3><p>Point DriftWatch at a GitHub repository. It finds your Architecture Decision Records (ADRs): the short documents where your team wrote down why it chose something. Access is read-only.</p></li>
        <li><span className="step-n">2</span><h3>Find the assumptions</h3><p>AI reads each decision and highlights the assumptions in it, quoting the exact sentence so you can verify it. It can also point out hidden assumptions the decision relies on.</p></li>
        <li><span className="step-n">3</span><h3>Approve a check</h3><p>For each assumption you care about, DriftWatch proposes a precise check: what to measure, the limit, and for how long. A person reviews and approves it. Nothing is watched without approval.</p></li>
        <li><span className="step-n">4</span><h3>Get told when it breaks</h3><p>DriftWatch measures your live system on a schedule and gives one of three clear answers. When an assumption breaks, it tells you which decision to review and shows the evidence.</p></li>
      </ol>
    </section>

    <section className="landing-section alt" id="answers">
      <h2>Three honest answers</h2>
      <div className="answers">
        <div><span className="pill pill-holding pill-lg">✓ Still true</span><p>The live numbers show the assumption still holds. Nothing to do.</p></div>
        <div><span className="pill pill-broken pill-lg">✕ Broken</span><p>The limit was crossed for long enough to matter. Review the decision that depends on it.</p></div>
        <div><span className="pill pill-unsure pill-lg">? Can't tell</span><p>The data is missing, too old or too thin. DriftWatch says so instead of guessing, so you can trust the other two answers.</p></div>
      </div>
    </section>

    <section className="landing-section" id="trust">
      <h2>Built to be trusted</h2>
      <div className="trust-grid">
        <div><h3>People approve, AI only drafts</h3><p>AI suggests assumptions and checks. A person approves every check before it runs.</p></div>
        <div><h3>Verdicts are plain code</h3><p>The answer is computed by fixed, testable rules, not by AI. The same data always gives the same answer.</p></div>
        <div><h3>Your numbers stay private</h3><p>Live measurement values are never sent to any AI. Only decision text and metric names are.</p></div>
        <div><h3>Every answer has evidence</h3><p>See the exact sentence in the ADR, the numbers measured, and download an evidence report.</p></div>
      </div>
      <div className="landing-cta"><h2>Ready to see your own decisions?</h2><button className="btn-lg" onClick={start}>{setupRequired ? "Create your account" : "Sign in"}</button></div>
    </section>
    <footer className="landing-foot"><span>DriftWatch</span><span>Evidence first. Uncertainty explicit.</span></footer>
  </div>;
}
