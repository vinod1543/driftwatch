// Help & guide: how DriftWatch works, every term in plain words, and FAQs.
import { PageHead } from "./ui";

const GLOSSARY: [string, string][] = [
  ["Architecture Decision Record (ADR)", "A short document where a team writes down an important technical choice, the options it considered, and why it chose one. DriftWatch reads these from GitHub."],
  ["Assumption", "Something the decision takes for granted, e.g. “traffic stays under 100 requests per second”. If it stops being true, the decision may no longer be right."],
  ["Hidden assumption", "An assumption that is not written in the decision but that the decision depends on. AI suggests these; a person must confirm them."],
  ["Check", "The precise, measurable version of an assumption: what to measure, the limit, and how long the limit must be crossed before it counts."],
  ["Approve", "A person confirms the check really tests the assumption. Nothing is watched until a check is approved."],
  ["Still true (SUPPORTED)", "The live measurements show the assumption holds."],
  ["Broken (CONTRADICTED)", "The live measurements crossed the limit for long enough. Review the decision that relies on this assumption."],
  ["Can't tell (UNCERTAIN)", "There are no measurements, they are too old, too few, or for the wrong service. DriftWatch refuses to guess."],
  ["Service", "One part of your system, such as the front-end or the payment service, as named in your monitoring."],
  ["Environment", "Where the service runs. “prod” (production) is the live system; “staging” is a test copy."],
  ["Limit", "The number in the assumption, such as 100 requests per second."],
  ["Counts as broken after", "How long the limit must be crossed in a row. Short spikes are normal and are ignored."],
  ["Look-back window", "How much recent history each check reads, e.g. the last 10 minutes."],
  ["Data available (coverage)", "The share of the window with usable measurements. Below the minimum, only an already established breach can give a definite answer."],
  ["Stale", "The newest measurement is too old to trust, e.g. because monitoring stopped."],
  ["Schedule", "How often DriftWatch runs a check: every minute, hour, day or week."],
  ["Prometheus", "The monitoring system DriftWatch reads live measurements from."],
  ["Recommendation", "A suggested next step based on the latest result, such as “review the decision” or “fix the monitoring”."],
  ["Evidence report", "A downloadable file with the assumption, the approved check, and the measured numbers. Useful for reviews and audits."],
  ["Early warning", "Open any assumption → Early Warning & Forecast. A supported check needs measurements on at least 5 of the last 14 days. Try the simulation to explore a traffic example without changing your check."],
];

export function Help() {
  return <>
    <PageHead title="Help & guide" lead="Everything in DriftWatch, explained in plain words."/>
    <nav className="toc card" aria-label="On this page"><a href="#/help" onClick={e => { e.preventDefault(); document.getElementById("h-what")?.scrollIntoView(); }}>What is DriftWatch?</a>
      <a href="#/help" onClick={e => { e.preventDefault(); document.getElementById("h-flow")?.scrollIntoView(); }}>Your first check, step by step</a>
      <a href="#/help" onClick={e => { e.preventDefault(); document.getElementById("h-pages")?.scrollIntoView(); }}>What each page is for</a>
      <a href="#/help" onClick={e => { e.preventDefault(); document.getElementById("h-terms")?.scrollIntoView(); }}>Words you will see</a>
      <a href="#/help" onClick={e => { e.preventDefault(); document.getElementById("h-faq")?.scrollIntoView(); }}>Common questions</a></nav>

    <section className="card prose" id="h-what">
      <h2>What is DriftWatch?</h2>
      <p>When a software team makes an important technical decision, it often writes it down in an <strong>Architecture Decision Record (ADR)</strong>. Every decision rests on <strong>assumptions</strong> about how the system will behave: how much traffic it gets, how fast it must respond, how many errors are acceptable.</p>
      <p>Systems change. Traffic grows, new features slow things down, and an assumption that was true last year quietly stops being true. Nobody notices, because nobody re-reads old decisions.</p>
      <p><strong>DriftWatch connects the two.</strong> It reads your decisions, helps you turn their assumptions into precise checks, and measures your live system to tell you when an assumption has broken and which decision to look at again.</p>
    </section>

    <section className="card prose" id="h-flow">
      <h2>Your first check, step by step</h2>
      <ol className="howto">
        <li><strong>Connect a repository.</strong> Go to <a href="#/decisions">Decisions</a> and type the GitHub repository that holds your ADRs, e.g. <code>Abelaa/pcmt</code>. DriftWatch lists the decision records it finds.</li>
        <li><strong>Open a decision.</strong> Click a decision record. AI reads it and lists the sentences that state an assumption, each an exact quote you can check on GitHub. The second tab shows hidden assumptions.</li>
        <li><strong>Watch an assumption.</strong> Click “Watch this assumption”, say which service and environment it applies to, and add it. Assumptions marked “About live system behaviour” (traffic, speed, errors) work best.</li>
        <li><strong>Set up the check.</strong> Choose “Guided setup” to see measurements for the service. Supply a limit and explain why it matters. You can also ask AI to interpret an explicit limit or write the check yourself.</li>
        <li><strong>Review and approve.</strong> Read the check in plain words. If it matches what the assumption means, tick the box, choose how often to check, and approve.</li>
        <li><strong>Record a review.</strong> Save how the measured evidence affects your decision. The report preserves the outcome and the version that produced it.</li>
        <li><strong>Read the answer.</strong> DriftWatch now checks on schedule. You will see “Still true”, “Broken” or “Can't tell”, with the reason and the numbers. Any change appears under <a href="#/alerts">Alerts</a>.</li>
      </ol>
      <p className="muted">Tip: right after monitoring starts, the first answers may be “Can't tell” because there are not enough measurements yet. This is correct and settles within about 10 minutes.</p>
    </section>

    <section className="card prose" id="h-pages">
      <h2>What each page is for</h2>
      <dl className="pages">
        <dt>Home</dt><dd>The overview: how many assumptions are still true, broken or unclear, what needs your attention, and a getting-started checklist for new workspaces.</dd>
        <dt>Decisions</dt><dd>Connect GitHub repositories, browse decision records, and pick assumptions to watch.</dd>
        <dt>Assumptions</dt><dd>Everything being watched. Open one to set up or change its check, see its history, read recommendations and download the evidence report.</dd>
        <dt>Alerts</dt><dd>A list of every change of answer. The number in the menu shows how many you have not seen yet.</dd>
        <dt>Settings</dt><dd>Your account and password, teammates, and exactly what DriftWatch shares with AI.</dd>
      </dl>
    </section>

    <section className="card prose" id="h-terms">
      <h2>Words you will see</h2>
      <dl className="glossary">{GLOSSARY.map(([t, d]) => <div key={t}><dt>{t}</dt><dd>{d}</dd></div>)}</dl>
    </section>

    <section className="card prose" id="h-faq">
      <h2>Common questions</h2>
      <h3>Does AI decide whether my assumption is broken?</h3>
      <p>No. AI only <em>suggests</em> assumptions and checks. A person approves every check. The answer itself is computed by fixed rules in ordinary code, so the same numbers always give the same answer.</p>
      <h3>What does DriftWatch send to AI?</h3>
      <p>The text of your decision records, the assumption text and any notes you add, and the <em>names</em> of the measurements in your monitoring. It never sends the measured values, your source code, or any passwords or keys. See Settings → AI and privacy for the exact list.</p>
      <h3>Why does it say “Can't tell”?</h3>
      <p>Because it would rather be honest than guess. The usual causes: monitoring has just started, the service name is wrong, or the monitoring stopped. The reason is always shown on the assumption's page.</p>
      <h3>An assumption is “Broken”. Is the decision wrong?</h3>
      <p>Not necessarily. It means the situation the decision was made for has changed. Read the decision again with the new numbers and either confirm it, update it, or record a new decision.</p>
      <h3>Can DriftWatch change my repository?</h3>
      <p>No. Access to GitHub is read-only.</p>
      <h3>How do I add a teammate?</h3>
      <p>Go to Settings → Team, enter their name, email and a starting password, and share the password with them privately.</p>
    </section>
  </>;
}
