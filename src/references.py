"""Method and database references used throughout ProteinScope.

Every algorithm docstring in the code base cites one of the keys in
``REFERENCES``. Each entry carries a full citation, a DOI URL and, where one
exists, a PubMed URL.

Verification status
-------------------
``verified`` records whether the DOI was confirmed to resolve at doi.org
from the build environment. The build sandbox had no outbound access to
doi.org, so every entry is currently marked ``False``. The identifiers are
the published ones for each article; run ``python -m tests.verify_links``
(or open each link) once on a networked machine and set ``verified`` to
``True`` after confirming.
"""

from __future__ import annotations

from typing import TypedDict


class Reference(TypedDict):
    """A single bibliographic reference."""

    key: str
    label: str
    citation: str
    doi_url: str
    pubmed_url: str
    category: str  # "method" or "database"
    verified: bool


def _ref(
    key: str,
    label: str,
    citation: str,
    doi: str,
    pmid: str = "",
    category: str = "method",
) -> Reference:
    """Build a Reference entry with normalised URLs."""
    return Reference(
        key=key,
        label=label,
        citation=citation,
        doi_url=f"https://doi.org/{doi}" if doi else "",
        pubmed_url=f"https://pubmed.ncbi.nlm.nih.gov/{pmid}/" if pmid else "",
        category=category,
        verified=False,
    )


REFERENCES: dict[str, Reference] = {
    r["key"]: r
    for r in [
        _ref(
            "kyte_doolittle1982",
            "Kyte and Doolittle (1982)",
            "Kyte J, Doolittle RF. A simple method for displaying the hydropathic "
            "character of a protein. J Mol Biol. 1982;157(1):105-132.",
            "10.1016/0022-2836(82)90515-0",
            "7108955",
        ),
        _ref(
            "chou_fasman1978",
            "Chou and Fasman (1978)",
            "Chou PY, Fasman GD. Prediction of the secondary structure of proteins "
            "from their amino acid sequence. Adv Enzymol Relat Areas Mol Biol. "
            "1978;47:45-148.",
            "10.1002/9780470122921.ch2",
            "364941",
        ),
        _ref(
            "needleman_wunsch1970",
            "Needleman and Wunsch (1970)",
            "Needleman SB, Wunsch CD. A general method applicable to the search for "
            "similarities in the amino acid sequence of two proteins. J Mol Biol. "
            "1970;48(3):443-453.",
            "10.1016/0022-2836(70)90057-4",
            "5420325",
        ),
        _ref(
            "smith_waterman1981",
            "Smith and Waterman (1981)",
            "Smith TF, Waterman MS. Identification of common molecular "
            "subsequences. J Mol Biol. 1981;147(1):195-197.",
            "10.1016/0022-2836(81)90087-5",
            "7265238",
        ),
        _ref(
            "gotoh1982",
            "Gotoh (1982)",
            "Gotoh O. An improved algorithm for matching biological sequences. "
            "J Mol Biol. 1982;162(3):705-708.",
            "10.1016/0022-2836(82)90398-9",
            "7166760",
        ),
        _ref(
            "blosum62",
            "Henikoff and Henikoff (1992), BLOSUM62",
            "Henikoff S, Henikoff JG. Amino acid substitution matrices from protein "
            "blocks. Proc Natl Acad Sci USA. 1992;89(22):10915-10919.",
            "10.1073/pnas.89.22.10915",
            "1438297",
        ),
        _ref(
            "guruprasad1990",
            "Guruprasad et al. (1990), instability index",
            "Guruprasad K, Reddy BV, Pandit MW. Correlation between stability of a "
            "protein and its dipeptide composition: a novel approach for predicting "
            "in vivo stability of a protein from its primary sequence. Protein Eng. "
            "1990;4(2):155-161.",
            "10.1093/protein/4.2.155",
            "2075190",
        ),
        _ref(
            "ikai1980",
            "Ikai (1980), aliphatic index",
            "Ikai A. Thermostability and aliphatic index of globular proteins. "
            "J Biochem. 1980;88(6):1895-1898.",
            "10.1093/oxfordjournals.jbchem.a133168",
            "7462208",
        ),
        _ref(
            "gasteiger2005",
            "Gasteiger et al. (2005), ProtParam",
            "Gasteiger E, Hoogland C, Gattiker A, Duvaud S, Wilkins MR, Appel RD, "
            "Bairoch A. Protein identification and analysis tools on the ExPASy "
            "server. In: Walker JM, editor. The Proteomics Protocols Handbook. "
            "Humana Press; 2005. p. 571-607.",
            "10.1385/1-59259-890-0:571",
        ),
        _ref(
            "bjellqvist1993",
            "Bjellqvist et al. (1993), pK values for pI",
            "Bjellqvist B, Hughes GJ, Pasquali C, Paquet N, Ravier F, Sanchez JC, "
            "Frutiger S, Hochstrasser D. The focusing positions of polypeptides in "
            "immobilized pH gradients can be predicted from their amino acid "
            "sequences. Electrophoresis. 1993;14(10):1023-1031.",
            "10.1002/elps.11501401163",
            "8125050",
        ),
        _ref(
            "pace1995",
            "Pace et al. (1995), extinction coefficients",
            "Pace CN, Vajdos F, Fee L, Grimsley G, Gray T. How to measure and predict "
            "the molar absorption coefficient of a protein. Protein Sci. "
            "1995;4(11):2411-2423.",
            "10.1002/pro.5560041120",
            "8563639",
        ),
        _ref(
            "lobry1994",
            "Lobry and Gautier (1994), aromaticity",
            "Lobry JR, Gautier C. Hydrophobicity, expressivity and aromaticity are "
            "the major trends of amino-acid usage in 999 Escherichia coli "
            "chromosome-encoded genes. Nucleic Acids Res. 1994;22(15):3174-3180.",
            "10.1093/nar/22.15.3174",
            "8065933",
        ),
        _ref(
            "hopp_woods1981",
            "Hopp and Woods (1981), hydrophilicity",
            "Hopp TP, Woods KR. Prediction of protein antigenic determinants from "
            "amino acid sequences. Proc Natl Acad Sci USA. 1981;78(6):3824-3828.",
            "10.1073/pnas.78.6.3824",
            "6167991",
        ),
        _ref(
            "vihinen1994",
            "Vihinen et al. (1994), flexibility",
            "Vihinen M, Torkkila E, Riikonen P. Accuracy of protein flexibility "
            "predictions. Proteins. 1994;19(2):141-149.",
            "10.1002/prot.340190207",
            "8090708",
        ),
        _ref(
            "eisenberg1982",
            "Eisenberg et al. (1982), hydrophobic moment",
            "Eisenberg D, Weiss RM, Terwilliger TC. The helical hydrophobic moment: "
            "a measure of the amphiphilicity of a helix. Nature. "
            "1982;299(5881):371-374.",
            "10.1038/299371a0",
            "7110359",
        ),
        _ref(
            "schiffer_edmundson1967",
            "Schiffer and Edmundson (1967), helical wheel",
            "Schiffer M, Edmundson AB. Use of helical wheels to represent the "
            "structures of proteins and to identify segments with helical "
            "potential. Biophys J. 1967;7(2):121-135.",
            "10.1016/S0006-3495(67)86579-2",
            "6048867",
        ),
        _ref(
            "ramachandran1963",
            "Ramachandran et al. (1963)",
            "Ramachandran GN, Ramakrishnan C, Sasisekharan V. Stereochemistry of "
            "polypeptide chain configurations. J Mol Biol. 1963;7:95-99.",
            "10.1016/S0022-2836(63)80023-6",
            "13990617",
        ),
        _ref(
            "uniprot2023",
            "UniProt Consortium (2023)",
            "The UniProt Consortium. UniProt: the Universal Protein Knowledgebase "
            "in 2023. Nucleic Acids Res. 2023;51(D1):D523-D531.",
            "10.1093/nar/gkac1052",
            "36408920",
            "database",
        ),
        _ref(
            "rcsb_pdb2023",
            "Burley et al. (2023), RCSB PDB",
            "Burley SK, Bhikadiya C, Bi C, et al. RCSB Protein Data Bank (RCSB.org): "
            "delivery of experimentally-determined PDB structures alongside one "
            "million computed structure models of proteins from artificial "
            "intelligence/machine learning. Nucleic Acids Res. "
            "2023;51(D1):D488-D508.",
            "10.1093/nar/gkac1077",
            "36420884",
            "database",
        ),
        _ref(
            "alphafold2021",
            "Jumper et al. (2021), AlphaFold",
            "Jumper J, Evans R, Pritzel A, et al. Highly accurate protein structure "
            "prediction with AlphaFold. Nature. 2021;596(7873):583-589.",
            "10.1038/s41586-021-03819-2",
            "34265844",
        ),
        _ref(
            "alphafold_db2022",
            "Varadi et al. (2022), AlphaFold DB",
            "Varadi M, Anyango S, Deshpande M, et al. AlphaFold Protein Structure "
            "Database: massively expanding the structural coverage of "
            "protein-sequence space with high-accuracy models. Nucleic Acids Res. "
            "2022;50(D1):D439-D444.",
            "10.1093/nar/gkab1061",
            "34791371",
            "database",
        ),
        _ref(
            "string2023",
            "Szklarczyk et al. (2023), STRING",
            "Szklarczyk D, Kirsch R, Koutrouli M, et al. The STRING database in "
            "2023: protein-protein association networks and functional enrichment "
            "analyses for any sequenced genome of interest. Nucleic Acids Res. "
            "2023;51(D1):D638-D646.",
            "10.1093/nar/gkac1000",
            "36370105",
            "database",
        ),
        _ref(
            "3dmol2015",
            "Rego and Koes (2015), 3Dmol.js",
            "Rego N, Koes D. 3Dmol.js: molecular visualization with WebGL. "
            "Bioinformatics. 2015;31(8):1322-1324.",
            "10.1093/bioinformatics/btu829",
            "25505090",
        ),
    ]
}

# Methods cited on each analysis page (keys into REFERENCES).
PAGE_METHODS: dict[str, list[str]] = {
    "sequence_input": ["uniprot2023"],
    "physchem": [
        "gasteiger2005",
        "bjellqvist1993",
        "kyte_doolittle1982",
        "guruprasad1990",
        "ikai1980",
        "pace1995",
        "lobry1994",
    ],
    "residue_profiles": [
        "kyte_doolittle1982",
        "hopp_woods1981",
        "vihinen1994",
        "schiffer_edmundson1967",
        "eisenberg1982",
    ],
    "secondary": ["chou_fasman1978"],
    "alignment": ["needleman_wunsch1970", "smith_waterman1981", "gotoh1982", "blosum62"],
    "mutation": ["gasteiger2005", "bjellqvist1993", "kyte_doolittle1982", "blosum62"],
    "structure": [
        "rcsb_pdb2023",
        "alphafold2021",
        "alphafold_db2022",
        "string2023",
        "3dmol2015",
        "ramachandran1963",
    ],
}

# Reference tool for validating physicochemical values.
PROTPARAM_TOOL_URL: str = "https://web.expasy.org/protparam/"


def get_reference(key: str) -> Reference:
    """Return the reference for ``key`` or raise KeyError with a clear message."""
    if key not in REFERENCES:
        raise KeyError(f"Unknown reference key: {key}")
    return REFERENCES[key]
