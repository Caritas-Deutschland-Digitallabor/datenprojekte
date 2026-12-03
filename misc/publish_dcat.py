"""Build dataset.ttl: the DCAT-AP description of data.csv for catalogue harvesters.

The CorrelAid data catalogue (catshop, ``reuse`` mode) harvests this document.
catshop expects one Turtle document with exactly one ``dcat:Dataset``, allows
only DCAT-AP classes as ``rdf:type`` and validates against the DCAT-AP 3 SHACL
shapes. Everything the dataset points to (publisher, license, media type) is
typed here too, because catshop copies each harvested graph on its own.

The CSV distribution links to data.csv pinned to a commit SHA, so the link is
stable: it keeps pointing at exactly the version this description was built
for. Pass the SHA and date of the commit that last changed data.csv:

    python misc/publish_dcat.py --sha <commit> --modified <YYYY-MM-DD>

The temporal coverage starts on the date the first project note was added to
the vault (Vault/Projekt), read from git history (the workflow checks out the
full history): that is when the collection began; data.csv is a later export. The projects carry
no start or end dates, and the collection keeps growing with the monthly
scrape, so the period ends at the last change to data.csv (--modified).

The ADMS type IRIs and the country are not given an rdf:type: typed as
skos:Concept or dct:Location they would need a skos:prefLabel or a bbox and
centroid to pass DCAT-AP validation.
"""

import argparse
import subprocess

from rdflib import Graph, Literal, Namespace, URIRef
from rdflib.namespace import DCAT, DCTERMS, FOAF, OWL, RDF, SKOS, XSD

REPO_RAW = "https://raw.githubusercontent.com/Caritas-Deutschland-Digitallabor/datenprojekte"
DCAT_URL = f"{REPO_RAW}/main/dataset.ttl"  # where catshop fetches this document
LANDING_PAGE = "https://civic-data.de/machen/projektsammlung/"

# Published by the Civic Data Lab, under the IRI its other datasets use, so
# catalogues merging them (cat.cdl.correlaid.org) see one agent.
PUBLISHER = URIRef("https://civic-data.de/#organization")
PUBLISHER_NAME = "Civic Data Lab"
PUBLISHER_SAME_AS = URIRef("http://www.wikidata.org/entity/Q136186131")
# Compiled by the Caritas Digitallabor.
CREATOR = URIRef("http://www.wikidata.org/entity/Q29508174")  # Deutscher Caritasverband
CREATOR_NAME = "Deutscher Caritasverband e.V."

LICENSE = URIRef("https://creativecommons.org/licenses/by/4.0/")
LICENSE_LABEL = "CC BY 4.0"
CSV_TYPE = URIRef("http://www.iana.org/assignments/media-types/text/csv")
LANG = Namespace("http://publications.europa.eu/resource/authority/language/")
VCARD = Namespace("http://www.w3.org/2006/vcard/ns#")
# The Civic Data Lab's shared contact point, the same IRI in every CDL dataset.
CONTACT = URIRef("https://civic-data.de/id/contact")
DCATAP = Namespace("http://data.europa.eu/r5r/")
ADMS = Namespace("http://www.w3.org/ns/adms#")
EXPERIMENTAL = URIRef("http://publications.europa.eu/resource/authority/planned-availability/EXPERIMENTAL")
DEVELOP = URIRef("http://publications.europa.eu/resource/authority/distribution-status/DEVELOP")
CSV_FORMAT = URIRef("http://publications.europa.eu/resource/authority/file-type/CSV")
IRREGULAR = URIRef("http://publications.europa.eu/resource/authority/frequency/IRREG")
PUBLIC = URIRef("http://publications.europa.eu/resource/authority/access-right/PUBLIC")
THEME_SOCI = URIRef("http://publications.europa.eu/resource/authority/data-theme/SOCI")
GERMANY = URIRef("http://publications.europa.eu/resource/authority/country/DEU")
NON_PROFIT = URIRef("http://purl.org/adms/publishertype/NonProfitOrganisation")
ATTRIBUTION = URIRef("http://purl.org/adms/licencetype/Attribution")

CSV_DESCRIPTION = {
    "de": "Semikolon-getrennte CSV-Datei mit einer Zeile pro Datenprojekt.",
    "en": "Semicolon-separated CSV file with one row per data project.",
}

TITLE = {
    "de": "Datenprojekte-Sammlung",
    "en": "Collection of data projects",
}
DESCRIPTION = {
    "de": (
        "Durchsuchbare Übersicht über verschiedene Arten und Einsatzbereiche von "
        "gemeinwohlorientierten Datenprojekten, zusammengetragen aus verschiedenen "
        "Quellen und eigenen Recherchen."
    ),
    "en": (
        "Searchable overview of different types and fields of application of "
        "public-interest data projects, compiled from various sources and our own research."
    ),
}
RIGHTS = {
    "de": (
        "Die Zusammenstellung steht unter CC BY 4.0. Einzelne Projekte stehen aufgrund "
        "der Anforderungen ihrer Quelle unter CC BY-NC-ND 4.0; die Lizenz jedes Projekts "
        "steht in der Spalte 'lizenz'."
    ),
    "en": (
        "The collection is licensed under CC BY 4.0. Some projects are licensed under "
        "CC BY-NC-ND 4.0 as required by their source; each project's license is given "
        "in the 'lizenz' column."
    ),
}
KEYWORDS = [
    ("Datenprojekte", "de"),
    ("Gemeinwohl", "de"),
    ("Zivilgesellschaft", "de"),
    ("data projects", "en"),
    ("public interest", "en"),
    ("civil society", "en"),
]


def first_published(path: str = "Vault/Projekt") -> str:
    """Date (YYYY-MM-DD) of the first commit that added a file under ``path``."""
    out = subprocess.run(
        ["git", "log", "--diff-filter=A", "--reverse", "--format=%cs", "--", path],
        capture_output=True, text=True, check=True,
    ).stdout.split()
    if not out:
        raise SystemExit(f"{path} has no commit in git history (shallow clone?)")
    return out[0]


def build_graph(sha: str, modified: str, temporal_start: str) -> Graph:
    g = Graph()
    g.bind("dcat", DCAT)
    g.bind("dct", DCTERMS)
    g.bind("foaf", FOAF)
    g.bind("vcard", VCARD)
    g.bind("dcatap", DCATAP)
    g.bind("adms", ADMS)

    dataset = URIRef(f"{DCAT_URL}#dataset")
    csv_dist = URIRef(f"{DCAT_URL}#distribution-csv")
    rights = URIRef(f"{DCAT_URL}#rights")
    temporal = URIRef(f"{DCAT_URL}#temporal")
    csv_url = URIRef(f"{REPO_RAW}/{sha}/data.csv")
    modified_lit = Literal(modified, datatype=XSD.date)

    g.add((dataset, RDF.type, DCAT.Dataset))
    for lang, text in TITLE.items():
        g.add((dataset, DCTERMS.title, Literal(text, lang=lang)))
    for lang, text in DESCRIPTION.items():
        g.add((dataset, DCTERMS.description, Literal(text, lang=lang)))
    g.add((dataset, DCTERMS.publisher, PUBLISHER))
    g.add((dataset, DCAT.contactPoint, CONTACT))
    g.add((dataset, DCTERMS.creator, CREATOR))
    g.add((dataset, DCTERMS.license, LICENSE))
    g.add((dataset, DCTERMS.rights, rights))
    g.add((dataset, DCTERMS.modified, modified_lit))
    g.add((dataset, DCTERMS.language, LANG.DEU))
    for text, lang in KEYWORDS:
        g.add((dataset, DCAT.keyword, Literal(text, lang=lang)))
    g.add((dataset, DCAT.landingPage, URIRef(LANDING_PAGE)))
    g.add((dataset, DCATAP.availability, EXPERIMENTAL))
    g.add((dataset, DCTERMS.accrualPeriodicity, IRREGULAR))
    g.add((dataset, DCTERMS.accessRights, PUBLIC))
    g.add((dataset, DCAT.theme, THEME_SOCI))
    g.add((dataset, DCTERMS.spatial, GERMANY))
    g.add((dataset, DCTERMS.temporal, temporal))
    g.add((dataset, DCAT.distribution, csv_dist))

    g.add((csv_dist, RDF.type, DCAT.Distribution))
    g.add((csv_dist, DCTERMS.title, Literal("CSV (Semikolon-getrennt)", lang="de")))
    g.add((csv_dist, DCTERMS.title, Literal("CSV (semicolon-separated)", lang="en")))
    for lang, text in CSV_DESCRIPTION.items():
        g.add((csv_dist, DCTERMS.description, Literal(text, lang=lang)))
    g.add((csv_dist, DCAT.accessURL, csv_url))
    g.add((csv_dist, DCAT.downloadURL, csv_url))
    g.add((csv_dist, DCAT.mediaType, CSV_TYPE))
    g.add((csv_dist, DCTERMS.format, CSV_FORMAT))
    g.add((csv_dist, DCTERMS.license, LICENSE))
    g.add((csv_dist, DCTERMS.rights, rights))
    g.add((csv_dist, DCTERMS.modified, modified_lit))
    g.add((csv_dist, DCATAP.availability, EXPERIMENTAL))
    g.add((csv_dist, ADMS.status, DEVELOP))

    # Supporting resources, typed with DCAT-AP classes only.
    g.add((PUBLISHER, RDF.type, FOAF.Agent))
    # Untagged names, so they merge with the same agent from other sources.
    g.add((PUBLISHER, FOAF.name, Literal(PUBLISHER_NAME)))
    g.add((PUBLISHER, OWL.sameAs, PUBLISHER_SAME_AS))
    g.add((PUBLISHER, DCTERMS.type, NON_PROFIT))
    # Repeated from the contact IRI's own vCard: harvesters do not dereference it.
    g.add((CONTACT, RDF.type, VCARD.Kind))
    g.add((CONTACT, RDF.type, VCARD.Organization))
    g.add((CONTACT, VCARD.fn, Literal("Civic Data Lab", lang="de")))
    g.add((CONTACT, VCARD.hasEmail, URIRef("mailto:mail@civic-data.de")))
    g.add((CONTACT, VCARD.hasURL, URIRef("https://civic-data.de/kontakt/")))
    g.add((CREATOR, RDF.type, FOAF.Agent))
    g.add((CREATOR, FOAF.name, Literal(CREATOR_NAME)))
    g.add((CREATOR, DCTERMS.type, NON_PROFIT))
    g.add((LICENSE, RDF.type, DCTERMS.LicenseDocument))
    g.add((LICENSE, DCTERMS.title, Literal(LICENSE_LABEL)))
    g.add((LICENSE, DCTERMS.type, ATTRIBUTION))
    g.add((temporal, RDF.type, DCTERMS.PeriodOfTime))
    g.add((temporal, DCAT.startDate, Literal(temporal_start, datatype=XSD.date)))
    g.add((temporal, DCAT.endDate, modified_lit))
    g.add((rights, RDF.type, DCTERMS.RightsStatement))
    for lang, text in RIGHTS.items():
        g.add((rights, DCTERMS.description, Literal(text, lang=lang)))
    g.add((CSV_TYPE, RDF.type, DCTERMS.MediaType))
    g.add((CSV_FORMAT, RDF.type, DCTERMS.MediaTypeOrExtent))
    g.add((IRREGULAR, RDF.type, DCTERMS.Frequency))
    g.add((PUBLIC, RDF.type, DCTERMS.RightsStatement))
    g.add((THEME_SOCI, RDF.type, SKOS.Concept))
    g.add((THEME_SOCI, SKOS.prefLabel, Literal("Bevölkerung und Gesellschaft", lang="de")))
    g.add((THEME_SOCI, SKOS.prefLabel, Literal("Population and society", lang="en")))
    g.add((LANG.DEU, RDF.type, DCTERMS.LinguisticSystem))

    return g


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--sha", required=True, help="commit that last changed data.csv")
    parser.add_argument("--modified", required=True, help="date of that commit (YYYY-MM-DD)")
    parser.add_argument("--output", default="dataset.ttl")
    args = parser.parse_args()

    build_graph(args.sha, args.modified, first_published()).serialize(args.output, format="turtle")
    print(f"Wrote {args.output} (data.csv @ {args.sha[:7]}, modified {args.modified})")


if __name__ == "__main__":
    main()
