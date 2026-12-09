const subjects = [
  {
    name: 'Ashwagandha',
    question: 'What does the evidence say about ashwagandha for stress?',
    image: '/media/ashwagandha.jpg',
    alt: 'Dried ashwagandha roots and leaves',
  },
  {
    name: 'Melatonin',
    question: 'What does the evidence say about melatonin for jet lag?',
    image: '/media/melatonin.jpg',
    alt: 'Pale flowers on a dark table at night',
  },
  {
    name: 'Turmeric',
    question: 'What does the evidence say about turmeric taken with warfarin?',
    image: '/media/turmeric.jpg',
    alt: 'Cut turmeric roots on a cream plate',
  },
  {
    name: 'Omega-3',
    question: 'What does the evidence say about omega-3 fish oil?',
    image: '/media/omega.jpg',
    alt: 'Golden capsules beside lemon peel',
  },
  {
    name: 'Magnesium',
    question: 'What does the evidence say about magnesium for sleep?',
    image: '/media/magnesium.jpg',
    alt: 'Magnesium crystals and a green herb on stone',
  },
]

export function Welcome({ onSend }: { onSend: (message: string) => void }) {
  return (
    <section className="welcome-stage">
      <div className="welcome-hero">
        <img className="welcome-hero-photo" src="/media/hero.jpg" alt="Still life of turmeric, leaves, and an amber bottle in morning light" />
        <div className="welcome-hero-copy">
          <h1>
            <span>Evidence,</span>
            <span>held</span>
            <span>quietly.</span>
          </h1>
          <p>Ask about an ingredient, a label, or an interaction. Answers stay tied to the evidence.</p>
        </div>
      </div>
      <div className="subject-head">
        <h2>Start from a subject</h2>
        <p>Choose a photograph to ask.</p>
      </div>
      <div className="subject-row">
        {subjects.map((subject) => (
          <button className="subject-card" key={subject.name} type="button" onClick={() => onSend(subject.question)}>
            <img src={subject.image} alt={subject.alt} />
            <span>{subject.name}</span>
          </button>
        ))}
      </div>
    </section>
  )
}
