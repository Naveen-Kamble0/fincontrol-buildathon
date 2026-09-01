import { useLayoutEffect, useRef } from "react";
import { gsap } from "gsap";
import { ScrollTrigger } from "gsap/ScrollTrigger";

import "./FinControlCinematic.css";

import reconciliationVisual from "../assets/fincontrol/fincontrol-reconciliation.svg";
import securityVisual from "../assets/fincontrol/fincontrol-security.svg";
import operationsVisual from "../assets/fincontrol/fincontrol-operations.svg";

gsap.registerPlugin(ScrollTrigger);

function FinControlCinematic() {
  const experienceRef = useRef(null);
  const aboutRef = useRef(null);

  useLayoutEffect(() => {
    const experience = experienceRef.current;

    if (!experience) return;

    const ctx = gsap.context(() => {
      const scene = experience.querySelector(".fc-scene");
      const panels = gsap.utils.toArray(".fc-panel");
      const progress = experience.querySelector(".fc-progress");

      if (!scene || panels.length === 0) return;

      /*
       * =======================================================
       * INITIAL STATE
       * =======================================================
       */

      gsap.set(panels, {
        autoAlpha: 0,
        y: 35,
        scale: 0.985,
      });

      gsap.set(panels[0], {
        autoAlpha: 1,
        y: 0,
        scale: 1,
      });

      /*
       * =======================================================
       * CINEMATIC SCROLL
       * =======================================================
       */

      const timeline = gsap.timeline({
        defaults: {
          ease: "power3.inOut",
        },

        scrollTrigger: {
          trigger: experience,
          start: "top top",
          end: "+=6200",
          scrub: 1.1,
          pin: scene,
          anticipatePin: 1,
          invalidateOnRefresh: true,
        },
      });

      /*
       * =======================================================
       * SCENE 1 — HERO HOLD
       * =======================================================
       */

      timeline.to({}, {
        duration: 1.5,
      });

      /*
       * =======================================================
       * HERO → FINANCIAL CONTROL
       * =======================================================
       */

      timeline.to(panels[0], {
        autoAlpha: 0,
        y: -45,
        scale: 0.97,
        duration: 0.9,
      });

      timeline.to({}, {
        duration: 0.25,
      });

      timeline.fromTo(
        panels[1],
        {
          autoAlpha: 0,
          y: 45,
          scale: 0.975,
        },
        {
          autoAlpha: 1,
          y: 0,
          scale: 1,
          duration: 1.1,
        }
      );

      /*
       * Hold Financial Control.
       */

      timeline.to({}, {
        duration: 1.4,
      });

      /*
       * =======================================================
       * FINANCIAL CONTROL → SECURITY
       * =======================================================
       */

      timeline.to(panels[1], {
        autoAlpha: 0,
        y: -45,
        scale: 0.97,
        duration: 0.9,
      });

      timeline.to({}, {
        duration: 0.25,
      });

      timeline.fromTo(
        panels[2],
        {
          autoAlpha: 0,
          y: 45,
          scale: 0.975,
        },
        {
          autoAlpha: 1,
          y: 0,
          scale: 1,
          duration: 1.1,
        }
      );

      /*
       * Hold Security.
       */

      timeline.to({}, {
        duration: 1.4,
      });

      /*
       * =======================================================
       * SECURITY → OPERATIONS
       * =======================================================
       */

      timeline.to(panels[2], {
        autoAlpha: 0,
        y: -45,
        scale: 0.97,
        duration: 0.9,
      });

      timeline.to({}, {
        duration: 0.25,
      });

      timeline.fromTo(
        panels[3],
        {
          autoAlpha: 0,
          y: 45,
          scale: 0.975,
        },
        {
          autoAlpha: 1,
          y: 0,
          scale: 1,
          duration: 1.1,
        }
      );

      /*
       * Hold Operations.
       */

      timeline.to({}, {
        duration: 1.6,
      });

      /*
       * =======================================================
       * SCROLL PROGRESS
       * =======================================================
       */

      ScrollTrigger.create({
        trigger: experience,
        start: "top top",
        end: "+=6200",

        onUpdate: (self) => {
          if (progress) {
            progress.style.height = `${self.progress * 100}%`;
          }
        },
      });
    }, experience);

    return () => {
      ctx.revert();
    };
  }, []);

  /*
   * =========================================================
   * ABOUT US NAVIGATION
   *
   * We do NOT use a normal href="#fc-about" jump because the
   * cinematic section is controlled by ScrollTrigger.
   *
   * Instead, we calculate the actual document position and
   * smoothly scroll there.
   * =========================================================
   */

  const handleAboutClick = (event) => {
    event.preventDefault();

    const aboutSection = aboutRef.current;

    if (!aboutSection) return;

    const targetPosition =
      aboutSection.getBoundingClientRect().top + window.scrollY;

    window.scrollTo({
      top: targetPosition,
      behavior: "smooth",
    });
  };

  return (
    <>
      {/* =====================================================
          FINCONTROL CINEMATIC EXPERIENCE
      ====================================================== */}

      <section
        ref={experienceRef}
        className="fc-experience"
      >
        <div className="fc-scene">

          {/* =================================================
              BACKGROUND
          ================================================== */}

          <div className="fc-background" />

          {/* =================================================
              PROGRESS
          ================================================== */}

          <div className="fc-progress-track">
            <div className="fc-progress" />
          </div>

          {/* =================================================
              SCENE 1 — HERO
          ================================================== */}

          <article className="fc-panel fc-panel-hero">

            {/* =================================================
                HERO NAVIGATION
            ================================================== */}

            <nav className="fc-hero-nav">

              <a
                href="#fc-about"
                className="fc-nav-link"
                onClick={handleAboutClick}
              >
                About Us
              </a>

              <a
                href="/login"
                className="fc-nav-link fc-login-link"
              >
                Login
              </a>

            </nav>

            {/* =================================================
                HERO CONTENT
            ================================================== */}

            <div className="fc-hero-content">

              <div className="fc-brand-mark">
                <span>FN</span>
              </div>

              <p className="fc-eyebrow">
                FINNOVA CAPITAL
              </p>

              <h1>
                FinControl <span>AI</span>
              </h1>

              <p className="fc-description">
                Financial operations control built for
                reconciliation, exceptions, security
                and operational trust.
              </p>

              <div className="fc-scroll-indicator">
                <span>SCROLL TO EXPLORE</span>
                <strong>↓</strong>
              </div>

            </div>

            {/* =================================================
                HERO FLOATING SYSTEM CARDS
            ================================================== */}

            <div className="fc-hero-visual">

              {/* Transaction Card */}

              <div className="fc-floating-card fc-transaction-card">

                <span className="fc-card-label">
                  TRANSACTION
                </span>

                <strong>
                  ₹84,520.00
                </strong>

                <span className="fc-matched">
                  ● MATCHED
                </span>

                <small>
                  Reference&nbsp;&nbsp; TXN-284920
                </small>

              </div>

              {/* Reconciliation Card */}

              <div className="fc-floating-card fc-chart-card">

                <span className="fc-card-label">
                  RECONCILIATION ENGINE
                </span>

                <div className="fc-match-rate">
                  98.7% MATCH
                </div>

                <div className="fc-chart">
                  <span />
                  <span />
                  <span />
                  <span />
                  <span />
                </div>

                <small>
                  Transactions checked
                  <strong>24,892</strong>
                </small>

              </div>

              {/* Security Card */}

              <div className="fc-floating-card fc-security-card">

                <div className="fc-check">
                  ✓
                </div>

                <div>
                  <strong>
                    Control verified
                  </strong>

                  <small>
                    All operational checks passed
                  </small>
                </div>

                <div className="fc-security-status">
                  SECURITY STATUS

                  <strong>
                    PROTECTED
                  </strong>
                </div>

              </div>

            </div>

          </article>

          {/* =================================================
              SCENE 2 — FINANCIAL CONTROL
          ================================================== */}

          <article className="fc-panel fc-panel-control">

            <div className="fc-panel-content">

              <p className="fc-eyebrow">
                FINANCIAL CONTROL
              </p>

              <h2>
                Every transaction.
                <br />
                <span>Under control.</span>
              </h2>

              <p className="fc-description">
                Reconciliation detects mismatches
                before they become operational
                problems.
              </p>

            </div>

            <img
              src={reconciliationVisual}
              alt=""
              className="fc-visual fc-visual-reconciliation"
            />

          </article>

          {/* =================================================
              SCENE 3 — SECURITY
          ================================================== */}

          <article className="fc-panel fc-panel-security">

            <div className="fc-panel-content">

              <p className="fc-eyebrow">
                SECURITY
              </p>

              <h2>
                Every action.
                <br />
                <span>Traceable.</span>
              </h2>

              <p className="fc-description">
                Secure operational controls keep
                financial activity accountable.
              </p>

            </div>

            <img
              src={securityVisual}
              alt=""
              className="fc-visual fc-visual-security"
            />

          </article>

          {/* =================================================
              SCENE 4 — OPERATIONS
          ================================================== */}

          <article className="fc-panel fc-panel-operations">

            <div className="fc-panel-content">

              <p className="fc-eyebrow">
                OPERATIONS
              </p>

              <h2>
                One system.
                <br />
                <span>Total control.</span>
              </h2>

              <p className="fc-description">
                Reconciliation, exceptions,
                investigation and auditability
                connected together.
              </p>

            </div>

            <img
              src={operationsVisual}
              alt=""
              className="fc-visual fc-visual-operations"
            />

          </article>

        </div>
      </section>

      {/* =====================================================
          ABOUT FINCONTROL

          This is deliberately OUTSIDE the cinematic
          ScrollTrigger section.

          Therefore the order is:

          HERO
            ↓
          FINANCIAL CONTROL
            ↓
          SECURITY
            ↓
          OPERATIONS
            ↓
          ABOUT FINCONTROL
      ====================================================== */}

      <section
        id="fc-about"
        ref={aboutRef}
        className="fc-about"
      >

        <div className="fc-about-inner">

          <p className="fc-eyebrow">
            ABOUT FINCONTROL
          </p>

          <h2>
            Financial operations.
            <br />
            <span>Under control.</span>
          </h2>

          <p className="fc-about-description">
            FinControl AI brings financial reconciliation
            into one controlled operational environment.
            It helps teams identify exceptions, maintain
            security, investigate activity and preserve
            complete operational visibility.
          </p>

        </div>

      </section>
    </>
  );
}

export default FinControlCinematic;