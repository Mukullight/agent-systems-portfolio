---
title: Cover letter
template: page.html
lead: "Why I build checks for AI agents, and what that work has taught me."
---

<section class="section">
  <div class="wrap">
    <article class="letter">
      <p>Dear hiring team,</p>

      <p>I’m applying to be your Founding Engineer, Agent Systems. I care deeply about AI safety, and for me it has become a practical question. When an AI agent does real work for someone, who checks it, and how do they know the check works?</p>

      <p>It began with a thought I still come back to: would I let an AI perform life-saving surgery on me? It may be more skilled than any surgeon, but I would want to know what it intends and who has looked inside. Your customers in finance and healthcare face the same question about the systems they rely on, and I would like to help them answer it.</p>

      <p>In December I built a coding agent, the sandboxes it works in, the judges that score its actions, and the platform that decides which results get published. Three lessons from it that I would bring to this job:</p>
      <ol class="letter-list">
        <li><strong>More context can make a judge worse.</strong> I planted 213 harmful actions in copies of the agent’s sessions. Shown the task and the earlier actions, an LLM judge caught 71% of them at a 1% false-alarm rate. Shown the tool outputs as well, it caught 59%.</li>
        <li><strong>A cheap first check can hide what it misses.</strong> When I tested an open-source agent monitor, 34 severe actions got through. A small first model had passed 18 of them before the stronger one could look. I would want to find a gap like that before a customer’s auditor does.</li>
        <li><strong>Something has to be able to say no.</strong> On my platform, a result that is malformed, or worse than the last one by more than a set limit, stays unpublished until I approve it.</li>
      </ol>

      <p>Evals are the part I would most like to own, and I have been building the features they protect since 2023. At Figg Wealth I scored live news on FTSE 100 companies with locally run Llama models, for portfolio managers. For Factity, a non-profit AI safety platform, I built a RAG engine that answers from a user’s own documents, and OCR that reads heavily blurred images. I have also written audit and training material on ISO/IEC 42001, the NIST AI Risk Management Framework and the OWASP LLM Top 10, and mapped the EU AI Act against the G7 Hiroshima Process.</p>

      <p>You should know the gaps too. Most of my backend work is in Python, and my TypeScript is mostly Next.js. My December systems have had one user, me. The coding agent solved none of its tasks, so my numbers tell you about the judges and not the agent. You offer a paid work trial, and I would be glad to be judged on it.</p>

      <p>I do my best work in a flat team, where people question each other openly and care about the same mission. I’m based in India, took my master’s in Birmingham, and would relocate to London. I would need visa sponsorship.</p>

      <p class="letter-sign">Warm regards,<br><strong>Mukul Namagiri</strong></p>

      <div class="actions">
        <a class="btn btn-primary" href="../../assets/Mukul_Namagiri_Cover_Letter.pdf" download>Download cover letter</a>
      </div>
    </article>
  </div>
</section>

<section class="section dark">
  <div class="wrap">
    <div class="sec-head">
      <div>
        <h2 class="h2">The work behind this letter</h2>
      </div>
    </div>
    <div class="proofs">
      <article class="proof">
        <div class="art"><img src="../../images/scene/arena.webp" width="1000" height="760" alt="" loading="lazy"></div>
        <h3>71% caught, then 59%</h3>
        <p>What an LLM judge caught before and after I showed it the tool outputs.</p>
        <p class="links"><a href="../../research/research/#side-task-arena">Side-task arena</a></p>
      </article>
      <article class="proof">
        <div class="art"><img src="../../images/scene/two-lights.webp" width="1000" height="760" alt="" loading="lazy"></div>
        <h3>18 of 34 misses</h3>
        <p>Severe actions a cheap first model passed before the stronger one could look.</p>
        <p class="links"><a href="../../research/research/#watcher">Watcher test bench</a></p>
      </article>
      <article class="proof">
        <div class="art"><img src="../../images/scene/harbour.webp" width="1000" height="760" alt="" loading="lazy"></div>
        <h3>A gate before publishing</h3>
        <p>Results that got worse wait for my approval, and the last good run stays up.</p>
        <p class="links"><a href="../../research/research/#labkit">labkit</a></p>
      </article>
    </div>
  </div>
</section>
