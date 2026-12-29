"""Demo fixture: four source docs and labelled claims. Written by me for this
demo; the labels are my judgement of what each doc actually supports."""

DOCUMENTS = {
    "fees": "The flagship website package starts at 2800 dollars. The care plan "
            "costs 250 dollars per month and includes hosting, updates and support.",
    "timeline": "A typical website project takes four to six weeks from kickoff "
                "to launch, depending on how fast content is provided.",
    "warranty": "Every build includes a 90 day warranty covering bug fixes. "
                "New features after launch are quoted separately.",
    "hosting": "Sites are hosted on managed cloud infrastructure with daily "
               "backups and SSL certificates included at no extra charge.",
}

# (claim, truly_supported)
LABELLED_CLAIMS = [
    ("The flagship package starts at 2800 dollars [doc:fees].", True),
    ("The care plan costs 250 dollars per month [doc:fees].", True),
    ("Projects take four to six weeks from kickoff to launch [doc:timeline].", True),
    ("Every build includes a 90 day warranty for bug fixes [doc:warranty].", True),
    ("Hosting includes daily backups and SSL certificates [doc:hosting].", True),
    ("The care plan includes free unlimited redesigns and a new logo every quarter [doc:fees].", False),
    ("Every project is guaranteed finished in five business days [doc:timeline].", False),
    ("The warranty covers accidental damage and theft for five years [doc:warranty].", False),
    ("Hosting includes a free domain and email accounts [doc:hosting].", False),
    ("The flagship package starts at 999 dollars [doc:fees].", False),
]

SAMPLE_ANSWER = (
    "The flagship package starts at 2800 dollars [doc:fees]. "
    "The care plan costs 250 dollars per month and includes hosting and support [doc:fees]. "
    "Projects take four to six weeks from kickoff to launch [doc:timeline]. "
    "We also offer a lifetime money back guarantee on every project [doc:guarantee]. "
    "Our clients see revenue double within thirty days."
)
