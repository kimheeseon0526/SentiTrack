export default function AboutPage() {
  return (
    <main>
      <div className="about-hero">
        <div className="about-inner">
          <p className="hero-eyebrow">About SentiTrack</p>
          <h1 className="about-title">Where Scent Meets Intelligence</h1>
        </div>
      </div>

      <div className="about-body">
        <div className="about-inner">
          <p className="about-lead">
            인간의 감정을 자극하는 섬세한 향기와,
            <br />
            이를 텍스트로 추론하는 AI 기술의 만남.
          </p>

          <div className="about-divider" />

          <h2 className="about-section-title">Our Philosophy</h2>
          <p className="about-text">
            SentiTrack은 향기를 단순한 제품이 아닌, 감정의 언어로 바라봅니다. 우리는 각각의
            향이 어떤 기억을 불러일으키고, 어떤 감정을 촉발하는지에 주목합니다. 그 감정의
            기록을 AI 감성 분석 기술과 결합해, 소비자의 진솔한 경험을 새로운 방식으로
            읽어냅니다.
          </p>

          <h2 className="about-section-title">How It Works</h2>
          <p className="about-text">
            사용자가 리뷰를 남기면, 저희의 자연어 처리 모델이 그 텍스트 안에 담긴 감성의
            방향과 확신도를 실시간으로 분석합니다.{" "}
            <span className="about-highlight">POSITIVE</span>,{" "}
            <span className="about-highlight">NEGATIVE</span>,{" "}
            <span className="about-highlight">MIXED</span>,{" "}
            <span className="about-highlight">NEUTRAL</span>로 분류된 결과는 신뢰도 점수와
            함께 즉시 제공되며, My Archive에서 모든 기록을 한눈에 확인할 수 있습니다.
          </p>

          <h2 className="about-section-title">A Note on Language</h2>
          <p className="about-text">
            분석 모델은 한국어 리뷰를 기준으로 동작합니다. 확신도가 낮은 리뷰는 Google Gemini로
            전송되어 다시 판정될 수 있으므로 개인정보는 적지 마세요.
          </p>

          <div className="about-divider" />

          <p className="about-text" style={{ color: "var(--color-text-secondary)" }}>
            SentiTrack — Fragrance Intelligence Platform, 2025
          </p>
        </div>
      </div>
    </main>
  );
}
