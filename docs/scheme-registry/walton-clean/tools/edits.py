"""Every edit made to walton.yml, in application order.

Line numbers are those of the ORIGINAL file (2068 lines).  Categories:
syntax, typo, variable, template, "repair — needs approval", and the
owner's decisions at the end: "repair — owner decision" (OWNER_REPAIRS)
and "addition — owner decision" (ADDITIONS).
"""

SYN = "syntax"
TYPO = "typo"
VAR = "variable"
TPL = "template"
REP = "repair — needs approval"
ADD = "addition — owner decision"
OWN = "repair — owner decision"
_D081 = ("D081, decided under the owner's standing rule of 2026-11-22 on ChatGPT's stage review, with the "
         "book's page images checked independently (proposal D081-D084): Walton, Reed and Macagno (2008), printed ")

# scheme id renames (typos), old -> new
ID_MAP = {
    "popular_practise": "popular_practice",
    "epistemic_ignorence": "epistemic_ignorance",
    "treat": "threat",
    "exeptional": "exceptional",
    "exeption_to_rule": "exception_to_rule",
}


def sub(line, old, new, category, reason, **kw):
    return dict(op="sub", line=line, old=old, new=new, category=category, reason=reason, **kw)


def subs(lines, old, new, category, reason, **kw):
    return dict(op="subs", lines=lines, old=old, new=new, category=category, reason=reason, **kw)


def rename(old, new, lines, category, reason, **kw):
    return dict(op="rename", old=old, new=new, lines=lines, category=category, reason=reason, **kw)


def insert(line, text, category, reason, **kw):
    return dict(op="insert", line=line, text=text, category=category, reason=reason, **kw)


def delete(line, before, category, reason, **kw):
    return dict(op="delete", line=line, before=before, category=category, reason=reason, **kw)


def arity(line, key, n, reason=None, **kw):
    r = reason or (f"language key without /arity is never used by Carneades (it looks up "
                   f"name/arity); every scheme uses {key} with {n} argument(s) and the template has {n} %s")
    return sub(line, f"  {key}:", f"  {key}/{n}:", TPL, r, **kw)


OPS = [
    # ------------------------------------------------------------------
    # 1. The six one-line syntax fixes that make the file load
    #    (REPORT.md section 2).  --syntax-only applies just these.
    # ------------------------------------------------------------------
    sub(691, "-smaller_part_property", "- smaller_part_property", SYN,
        "no space after '-': YAML reads the exceptions value as a string, not a list", syntax_only=True),
    sub(732, "id:opposition", "id: opposition", SYN,
        "no space after 'id:': YAML reads a plain string and the next line fails "
        "(the file's load error 'line 733: mapping values are not allowed')", syntax_only=True),
    dict(op="set", line=869, before="      title: Argument From Values - Variant 1: Positive Value ",
         after='      title: "Argument From Values - Variant 1: Positive Value"', category=SYN,
         reason="unquoted title containing ': ' is a YAML error (trailing space dropped)", syntax_only=True),
    dict(op="set", line=884, before="      title: Argument From Values - Variant 2: Negative Value",
         after='      title: "Argument From Values - Variant 2: Negative Value"', category=SYN,
         reason="unquoted title containing ': ' is a YAML error", syntax_only=True),
    sub(1587, "-not_necessarily_true", "- not_necessarily_true", SYN,
        "no space after '-': YAML reads a string where a list is expected", syntax_only=True),
    sub(1602, "-rule_changed", "- rule_changed", SYN,
        "no space after '-': YAML reads a string where a list is expected", syntax_only=True),

    # ------------------------------------------------------------------
    # 2. Other syntax: keys the importer ignores, unparsable formula,
    #    duplicate YAML keys, a reserved word used as a predicate.
    # ------------------------------------------------------------------
    sub(418, "assumption:", "assumptions:", SYN,
        "misspelled key: yaml.v2 silently ignores 'assumption:', so generally_accepted(A) was dropped"),
    sub(838, "needed_nonarbitrary((A,F)", "needed_nonarbitrary(A,F)", SYN,
        "unbalanced '((': the term does not parse and InstantiateScheme silently dropped this premise"),
    delete(55, '  biased/1: "%s is biased."', SYN,
           "duplicate key biased/1 (also line 56); YAML keeps only the later one, so this line was "
           "never used; deleting it leaves the loaded language unchanged"),
    delete(150, '  good/1: "%s is good."', SYN,
           "duplicate key good/1, identical to line 149"),
    sub(372, "  true/1:", "  is_true/1:", SYN,
        "'true' is the boolean constant to the Carneades term parser, so 'true/1' is not a predicate "
        "symbol (validator); predicate renamed is_true, same template"),
    sub(431, "- true(A)", "- is_true(A)", SYN,
        "predicate 'true' renamed is_true (see line 372); the statement is unchanged"),

    # ------------------------------------------------------------------
    # 3. Variables
    # ------------------------------------------------------------------
    # primed variables: the term parser reads ' as the start of a quoted atom,
    # so every formula containing P' etc. was dropped and no argument was built
    subs([712, 714, 716], "P'", "P2", VAR,
         "primed variable P' does not parse (' starts a quoted atom); renamed P2 within the scheme"),
    subs([725, 727, 729], "P'", "P2", VAR,
         "primed variable P' does not parse (' starts a quoted atom); renamed P2 within the scheme"),
    subs([738, 740, 742], "P'", "P2", VAR,
         "primed variable P' does not parse (' starts a quoted atom); renamed P2 within the scheme"),
    subs([751, 753, 755, 756], "X'", "X2", VAR,
         "primed variable X' does not parse (' starts a quoted atom); renamed X2 within the scheme"),
    subs([764, 766], "X'", "X2", VAR,
         "primed variable X' does not parse (' starts a quoted atom); renamed X2 within the scheme"),
    subs([764, 766, 768], "A'", "A2", VAR,
         "primed variable A' does not parse (' starts a quoted atom); renamed A2 within the scheme"),
    subs([777, 779, 781], "R'", "R2", VAR,
         "primed variable R' does not parse (' starts a quoted atom); renamed R2 within the scheme"),
    sub(684, "[Y,X,P]", "[Y,X,A]", VAR,
        "A is used in 3 formulas but undeclared (non-ground statements); P is declared but used nowhere "
        "(validator: 'declared but not used'); the category file A_reasoning/2 declares [Y,X,A]"),
    sub(817, "[A,P]", "[A,F]", VAR,
        "F is used in all 4 property formulas but undeclared (non-ground statements); P is declared "
        "but used nowhere (validator: 'declared but not used'); P is the misnamed F"),
    sub(1565, "[A1,A2,A,P]", "[A1,A2,A,P,F]", VAR,
        "F is used in individuals_propoerty(A1,F,A2) but undeclared (non-ground statement); declared"),

    # ------------------------------------------------------------------
    # 4. D081 repairs (proposal D081-D084), decided under the owner's standing rule.
    # ------------------------------------------------------------------
    insert(495, "      - morally_acceptable_action(X,A)", OWN,
           _D081 + "p. 312, entry 4.6: empty conclusions: Carneades built no argument; the 'Therefore, ...' formula listed as the "
           "first premise is the conclusion (as in the category file B/4)"),
    delete(497, "      -  morally_acceptable_action(X,A)", OWN,
           _D081 + "p. 312, entry 4.6: moved to conclusions (line 495); it was the scheme's conclusion listed as a premise"),
    sub(908, "great_sacrifice(S,A,X)", "great_sacrifice(S,A,V)", OWN,
        _D081 + "p. 322, entry 20: undeclared X made the premise non-ground, and the value V occurred only in the conclusion; "
        "the template's third argument is 'the value %s', i.e. V"),
    sub(768, "if_treatment_required(X,A,A2,X)", "if_treatment_required(X,A,A2,X2)", OWN,
        _D081 + "p. 318, entry 12.1: the 4th argument repeats X where the template says 'the contrary treatment %s', i.e. X2; "
        "otherwise X2 occurs only in the conclusion (validator error). Preserve WAG's treatment-first variable roles."),
    sub(1557, "- reapplication_sequence", "- reapplication_sequence(A2,A,P)", OWN,
        _D081 + "pp. 340-341, entry 51: the chain links clear case A2 to A for the same property P. "
        "The former binary repair bound A but could reuse chain evidence concerning a different property."),
    sub(306, "  reapplication_sequence:", "  reapplication_sequence/3:", OWN,
        _D081 + "pp. 340-341, entry 51: template for the property-scoped reapplication_sequence(A2,A,P) (line 1557)"),
    sub(306, '"A sequence of modus ponens subarguments, a premise set linking premises and conclusions from the clear area through the grey area."',
        '"A chain of modus ponens steps leads from %s, in the clear area, through the grey area to %s, each step concerning %s."', OWN,
        _D081 + "pp. 340-341, entry 51: the template names both ends of the chain and its property, in our own words"),

    # ------------------------------------------------------------------
    # 5. Language keys without /arity (29)
    # ------------------------------------------------------------------
    arity(10, "accept_saying", 0),
    arity(42, "attack_well_supported", 0),
    arity(43, "background", 0),
    arity(51, "being_credible", 0),
    arity(87, "character_revelant", 0),
    arity(102, "correctly_report", 0),
    arity(118, "do_obligator", 0),
    arity(132, "excuse", 0, "language key without /arity; regulative_rule uses 'excuse' with 0 arguments "
          "(excuse/1 is a different predicate, used by plea_for_excuse)"),
    sub(132, '"%s has an adequate', '"The agent has an adequate', TPL,
        "excuse is used with 0 arguments, so the template may not contain %s"),
    arity(147, "goal_prestige", 0),
    arity(208, "means_end", 1),
    arity(219, "more_important_ends", 0),
    arity(221, "more_reliable", 0),
    arity(242, "not_necessarily_true", 0),
    arity(243, "not_normal", 0),
    arity(251, "oficcial_rulebook", 3),
    arity(255, "other_consequences", 1),
    arity(260, "ought_to_continue", 2),
    arity(297, "proper_sequence", 0),
    arity(302, "prudential", 1),
    arity(313, "reference_class", 0),
    arity(323, "rule_changed", 0),
    arity(337, "should_not", 1),
    arity(346, "speakers_correct", 0),
    arity(354, "strong_advocate", 3),
    arity(357, "strongly_occur", 1, "language key without /arity; negative_consequences_prudential uses "
          "strongly_occur(X) with 1 argument"),
    sub(357, " consequences %s may", " consequences may", TPL,
        "strongly_occur is used with 1 argument (X); the template had a second %s"),
    arity(364, "sufficient_evidence", 0),
    arity(366, "synonymous", 0),
    arity(390, "waste_bad_thing", 2),

    # ------------------------------------------------------------------
    # 6. Templates whose %s count does not fit the predicate (14)
    # ------------------------------------------------------------------
    sub(17, "  action_fit_quality/1:", "  action_fit_quality/0:", TPL,
        "template has no %s for arity 1; no scheme uses the predicate, so the arity is set to fit the "
        "template instead of inventing an argument"),
    sub(50, "%v", "%s", TPL, "'%v' is not a %s verb (WAG lint error)"),
    sub(60, "bring about % more", "bring about %s more", TPL,
        "malformed verb '% m' printed '%!m(string=...)ore'"),
    sub(88, ", some cited bad consequences, %s, will follow.", ", some cited bad consequences will follow.", TPL,
        "cited_bad_consequences is used with 1 argument (X); the second %s printed '%!s(MISSING)'"),
    sub(97, "  conflict_goals/2:", "  conflict_goals/3:", TPL,
        "the template has 3 %s and both schemes use conflict_goals(P,A2,A) with 3 arguments"),
    sub(139, "in favor of %s.", "in favor of it.", TPL,
        "favor is used with 1 argument (A); both %s meant A, the second printed '%!s(MISSING)'"),
    sub(200, '"% is %s."', '"%s is %s."', TPL, "malformed verb '% i' printed '%!i(string=...)s'"),
    sub(245, '"%is not required."', '"%s is not required."', TPL,
        "malformed verb '%i' printed '%!i(string=...)s'"),
    sub(256, "and A %s true", "and it is true", TPL,
        "the predicate has 2 arguments (A,C); 'A %s' was the variable name plus a stray %s ('A is true')"),
    sub(277, "in regard to %s.", "in regard to it.", TPL,
        "popular_practise is used with 1 argument (A); both %s meant A, the second printed '%!s(MISSING)'"),
    sub(281, "  position_to_know_group/1:", "  position_to_know_group/2:", TPL,
        "the template has 2 %s and the scheme uses position_to_know_group(G,A)"),
    sub(328, '"%s has a great value."', '"%s has a great value %s."', TPL,
        "sacrifice_value is used with 2 arguments (A,V); the value V was printed as '%!(EXTRA ...)'"),
    sub(329, "  same_meaning/2:", "  same_meaning/3:", TPL,
        "the template has 3 %s and the scheme uses same_meaning(L,W,D)"),
    sub(350, '"A is a special type', '"%s is a special type', TPL,
        "special_proposition is used with 2 arguments (A,K); the first was written as the letter A"),

    # ------------------------------------------------------------------
    # 7. Missing templates for used predicates
    # ------------------------------------------------------------------
    insert(68, '  cannot_present_sametime/3: "%s cannot present %s and %s at the same time and in the same respect."', TPL,
           "opposition-normative uses cannot_present_sametime(A,X,X2) with 3 arguments; only /2 had a template"),
    insert(110, '  data_set/2: "%s is a set of data or supposed facts in case %s."', TPL,
           "abductive_backward uses data_set(D,A) with 2 arguments; only data_set/1 had a template"),

    # ------------------------------------------------------------------
    # 8. Typos: template words
    # ------------------------------------------------------------------
    sub(27, "also commined to", "also committed to", TYPO, "template word 'commined'"),
    sub(28, "has commiued herself", "has committed herself", TYPO, "template word 'commiued' (OCR)"),
    sub(40, "I wil l see", "I will see", TYPO, "template word 'wil l'"),
    sub(42, "Allegration", "Allegation", TYPO, "template word 'Allegration'"),
    sub(80, "In arguement", "In argument", TYPO, "template word 'arguement'"),
    sub(85, "argument depent on", "argument depends on", TYPO, "template word 'depent'"),
    sub(87, "the arguement was", "the argument was", TYPO, "template word 'arguement'"),
    sub(87, "of character revelant.", "of character relevant.", TYPO, "template word 'revelant'"),
    sub(102, "Oflicial rulelebooks", "Official rulebooks", TYPO, "template words 'Oflicial rulelebooks' (OCR)"),
    sub(118, "prohibite -obligator-", "prohibited -obligatory-", TYPO,
        "template words 'prohibite -obligator-' (cf. obligatory/1: 'prohibited -obligatory-')"),
    sub(121, "to achive.", "to achieve.", TYPO, "template word 'achive'"),
    sub(139, "as truei that", "as true that", TYPO, "template word 'truei'"),
    sub(151, "represen ts", "represents", TYPO, "template word 'represen ts' (OCR)"),
    sub(195, "by vinue of", "by virtue of", TYPO, "template word 'vinue' (OCR)"),
    sub(213, "Appearence", "Appearance", TYPO, "template word 'Appearence'"),
    sub(218, "More effecient", "More efficient", TYPO, "template word 'effecient'"),
    sub(218, "also brin about", "also bring about", TYPO, "template word 'brin'"),
    sub(231, "If thte situation", "If the situation", TYPO, "template word 'thte'"),
    sub(231, "would he true", "would be true", TYPO, "template word 'he' for 'be' (OCR)"),
    sub(256, "presum ption", "presumption", TYPO, "template word 'presum ption' (OCR)"),
    sub(312, "%s recieves the", "%s receives the", TYPO, "template word 'recieves'"),
    sub(325, "type o f action", "type of action", TYPO, "template word 'o f' (OCR)"),
    sub(344, "caryying", "carrying", TYPO, "template word 'caryying'"),
    sub(354, "a stron way", "a strong way", TYPO, "template word 'stron'"),
    sub(361, "availablle", "available", TYPO, "template word 'availablle'"),
    sub(378, "generalzation", "generalization", TYPO, "template word 'generalzation'"),
    sub(378, "is an typical", "is a typical", TYPO, "template article 'an typical' (the review of proposal D014-D054, N5)"),

    # ------------------------------------------------------------------
    # 9. Typos: scheme ids and titles
    # ------------------------------------------------------------------
    sub(1143, "epistemic_ignorence", "epistemic_ignorance", TYPO, "scheme id 'ignorence'"),
    sub(1310, "id: treat", "id: threat", TYPO, "scheme id 'treat' for 'threat' (title: Argument From Threat)"),
    sub(1645, "id: exeptional", "id: exceptional", TYPO, "scheme id 'exeptional'"),
    sub(1976, "exeption_to_rule", "exception_to_rule", TYPO, "scheme id 'exeption'"),
    sub(571, "Popular Practise", "Popular Practice", TYPO, "title: 'Practise' (the noun is 'practice')"),
    sub(734, "Descriptive Scheme 2", "Descriptive Scheme 3", TYPO,
        "title of opposition-descriptive_3 repeated 'Scheme 2' (same as opposition-descriptive_2)"),
    sub(1145, "Ignorence", "Ignorance", TYPO, "title 'Ignorence'"),
    sub(1312, "From Treat", "From Threat", TYPO, "title 'Treat' for 'Threat'"),
    sub(1326, "Ad Baculum Treat", "Ad Baculum Threat", TYPO, "title 'Treat' for 'Threat'"),
    sub(1576, "Physical Worl Premise", "Physical World Premise", TYPO, "title 'Worl'"),
    sub(1591, "Physical Worl Premise", "Physical World Premise", TYPO, "title 'Worl'"),

    # ------------------------------------------------------------------
    # 10. Typos: OCR errors in sources
    # ------------------------------------------------------------------
    subs([410, 645, 657, 874, 889, 1550], "lnformal Logic", "Informal Logic", TYPO, "source: 'lnformal' (OCR l for I)"),
    sub(669, "Informal Iogic", "Informal Logic", TYPO, "source: 'Iogic' (OCR I for l)"),
    subs([788, 802], "Struktur rmd Funktion", "Struktur und Funktion", TYPO, "source: 'rmd' (OCR for 'und')"),
    subs([815, 831], "Argumentation Schmes", "Argumentation Schemes", TYPO, "source: 'Schmes'"),
    sub(901, "A Trtalise on", "A Treatise on", TYPO, "source: 'Trtalise' (OCR)"),
    subs([1037, 1050, 1063], "A Trtatise on", "A Treatise on", TYPO, "source: 'Trtatise' (OCR)"),
    sub(1024, "Artificial lntelligence", "Artificial Intelligence", TYPO, "source: 'lntelligence' (OCR l for I)"),
    subs([1111, 1127], "Arguments from lgnorance", "Arguments from Ignorance", TYPO, "source: 'lgnorance' (OCR l for I)"),
    sub(1148, "Quaerterly", "Quarterly", TYPO, "source: 'Quaerterly'"),
    sub(1608, "Wayrw Grennan", "Wayne Grennan", TYPO, "source: 'Wayrw' (OCR; cf. line 1635 'Wayne Grennan')"),

    # ------------------------------------------------------------------
    # 11. Typos: misspelled predicate names, renamed everywhere they occur
    #     (language key and formulas).  Runs last, after the key and word
    #     edits above.
    # ------------------------------------------------------------------
    delete(278, '  posible/1: "%s is possible."', TYPO,
           "'posible' is a misspelling of 'possible'; renamed in its only use (line 1105), which then "
           "uses the existing template possible/1 (line 284); a second possible/1 key would be a duplicate"),
    rename("posible", "possible", [1105], TYPO, "misspelled predicate 'posible'"),
    rename("all_parts_propert", "all_parts_property", [26, 674, 702], TYPO, "misspelled predicate"),
    rename("arguement_not_accepted", "argument_not_accepted", [38, 1461], TYPO, "misspelled predicate"),
    rename("beyond_contetion", "beyond_contention", [54, 1555], TYPO, "misspelled predicate"),
    rename("bring_relive", "bring_relief", [61, 1388], TYPO, "misspelled predicate ('relive' for 'relief')"),
    rename("cannot_recieve_evaluation", "cannot_receive_evaluation", [69, 753], TYPO, "misspelled predicate"),
    rename("certainity_no_need", "certainty_no_need", [80, 825], TYPO, "misspelled predicate"),
    rename("character_revelant", "character_relevant", [87, 1451], TYPO, "misspelled predicate"),
    rename("commined_to", "committed_to", [1408], TYPO,
           "misspelled predicate in commitment1's conclusion; committed_to/2 (line 96) is its template, "
           "and the category file B/2 has committed_to(A,Y)"),
    rename("commited_opposite", "committed_opposite", [91, 1497], TYPO, "misspelled predicate"),
    rename("easy_to_achive", "easy_to_achieve", [121, 1070], TYPO, "misspelled predicate"),
    rename("evidence_not_commited", "evidence_not_committed", [130, 1482], TYPO, "misspelled predicate"),
    rename("individuals_propoerty", "individuals_property", [194, 1570], TYPO, "misspelled predicate"),
    rename("not_has_propery", "not_has_property", [239, 1567], TYPO, "misspelled predicate"),
    rename("oficcial_rulebook", "official_rulebook", [251, 1599], TYPO, "misspelled predicate"),
    rename("part_propert", "part_property", [262, 686], TYPO, "misspelled predicate"),
    rename("popular_practise", "popular_practice", [277, 569, 579], TYPO,
           "misspelled predicate and scheme id ('practise' for the noun 'practice')"),
    rename("property_precion_needed", "property_precision_needed", [299, 822], TYPO, "misspelled predicate"),
    rename("reasonable_belive", "reasonable_believe", [309, 1699], TYPO, "misspelled predicate"),
    rename("recieves_evaluation", "receives_evaluation", [312, 756], TYPO, "misspelled predicate"),
    rename("situation_necessiy", "situation_necessity", [344, 1083], TYPO, "misspelled predicate"),
    rename("succesful_account", "successful_account", [359], TYPO, "misspelled predicate"),
    rename("succesful_diagram", "successful_diagram", [360, 1203], TYPO, "misspelled predicate"),
    rename("vaguness_recejted", "vagueness_rejected", [385, 819], TYPO, "misspelled predicate"),
]

# A soft hyphen (U+00AD) stands for the dash in the first Bench-Capon citation of the two value schemes, so most
# renderers print "pp.429448". Found while drafting the catalogue, 2026-10-22.
OPS += [sub(n, "pp.429\u00ad448", "pp. 429-448", TYPO, "source: a soft hyphen (U+00AD) in place of the page range's dash")
        for n in (872, 887)]

# ----------------------------------------------------------------------
# Repairs the owner decided, 2026-10-22. Applied after every edit above,
# so the renames do not touch them.
_NEG = ("the conclusion is used by no other scheme, so a slippery slope never meets the consequence and practical "
        "reasoning schemes' should_be_performed(A); the book's conclusion (49) is that A should not be brought about")
_YEAR = ("the book's compendium cites these pages (49, pp. 93, 95) as 1992, as do walton.yml's three other citations "
         "of the same book, and booksellers' listings date the Vale Press edition 1992; the book's ch. 4 (p. 114) cites "
         "p. 93 for gradualism as 'Walton, 1999', which the book's reference list (not checked) may give as another work")
_NV = ("the conclusion was copied from positive_value and says the opposite of the book's 19.2 (the negative value is "
       "a reason to retract commitment to the goal)")
OWNER_REPAIRS = [
    dict(op="set", line=255,
         before='  other_consequences/1: "There are some good or bad consequences of doing %s should be taken into account."',
         after='  other_consequences/1: "Doing %s also has consequences of the opposite kind that outweigh the ones cited."',
         category=OWN,
         reason="the exception now carries the book's 33/CQ3 in the three consequence schemes (below), and an exception that "
                "holds defeats the argument whatever the weights; so it must say that the opposite consequences outweigh "
                "the cited ones, not only that some exist. The old template was also ungrammatical. In our own words"),
    sub(2000, "negative_consequences(A)", "¬should_be_performed(A)", OWN, _NEG),
    sub(1997, "1999", "1992", OWN, _YEAR),
    sub(2009, "1999", "1992", OWN, _YEAR),
    sub(892, "reason_retaining_goal(V,G)", "reason_retracting_goal(V,G)", OWN, _NV),
    insert(308, '  reason_retracting_goal/2: "%s is a reason to give up commitment to goal %s."', OWN,
           "template for negative_value's new conclusion, in our own words"),
    dict(op="set", line=229,
         before='  negative_affects/3: "The fact that value %s is negative affects the interpretation and therefore the '
                'evaluation of goal %s of agent %s, if value is bad, it supports commitment to goal."',
         after='  negative_affects/3: "That value %s is negative bears on how goal %s of agent %s is judged: a bad value '
               'counts against commitment to the goal."',
         category=OWN, reason="the template said that a bad value supports commitment to the goal, the opposite of the "
                              "book's 19.2; rewritten in our own words"),
]

# ----------------------------------------------------------------------
# Additions the owner decided. Applied after the repairs above.
#
# 2026-10-22: compendium 33.3, Reasoning from Negative Consequences. The
# category file A_reasoning/3_practical-reasoning.yml formalizes it in a
# second block with the id negative_consequences (lines 511-524 there);
# the master has only the first block of that id, so 33.3 had no scheme.
# It comes in under a new id, with its empty variable list filled in, and
# with templates in our own words: the category file's own templates
# repeat the book's premises (and one has a typo). Its conclusion is
# ¬should_be_performed(A), like negative_consequences', instead of the
# category file's not_bring_about(A), threat's predicate, so that the
# consequence arguments can rebut one another; and it has the exception
# other_consequences(A), like the other consequence schemes (below).
_R33 = ("compendium 33.3 (Reasoning from Negative Consequences), formalized in the category file "
        "A_reasoning/3_practical-reasoning.yml under the duplicate id negative_consequences and missing from the "
        "master; added under a new id by the owner's decision of 2026-10-22")
_T33 = "template for the 33.3 scheme added below, in our own words (the category file's repeats the book)"
ADDITIONS = [
    insert(21, '  agent_bring_about/2: "Bringing about %s would lead to %s."', ADD, _T33),
    insert(46, '  bad_for_goals/1: "%s would harm the agent\'s goals."', ADD, _T33),
] + [insert(1897, text, ADD, _R33, scheme="negative_consequences_reasoning") for text in [
    "  - id: negative_consequences_reasoning",
    "    meta:",
    "      title: Argument From Consequences - Reasoning From Negative Consequences",
    "      source: >",
    "             Douglas Walton, A Pragmatic Theory of Fallacy.",
    "             Tuscaloosa and London: University of Alabama Press, 1995. pp. 155-156.",
    "             Douglas Walton, Scare Tactics. Dordrecht: Kluwer, 2000, p. 123.",
    "    variables: [A,B]",
    "    conclusions:",
    "      - ¬should_be_performed(A)",
    "    premises:",
    "      - agent_bring_about(A,B)",
    "      - bad_for_goals(B)",
    "    exceptions:",
    "      - other_consequences(A)",
    "      ",
]]
# 2026-10-22: the book's question about other, opposite consequences (33/CQ3, printed for 33.1-33.4) had a formula
# only in negative_consequences_prudential (33.4); the other three consequence schemes get the same exception.
_OC = ("the book's 33/CQ3 (other, opposite consequences) applies to 33.1-33.4; walton.yml had its formula, the "
       "exception other_consequences, only in negative_consequences_prudential")
ADDITIONS += [insert(n, text, ADD, _OC) for n in (1896, 1925) for text in ("    exceptions:", "      - other_consequences(A)")]
# 2026-10-22: compendium 10.2 and 53 had no scheme in walton.yml; the upstream category files formalize them
# (whole_into_parts, full_slippery_slope). Both come in under their upstream ids, with templates in our own words
# (the category files' repeat the book's premises). full_slippery_slope also gets the compendium's reference as its
# source (the category file's is empty), and arguments for its two 0-ary atoms, which are about the series of cases at
# hand: a 0-ary atom is one statement for every instance (CHANGELOG, "0-ary atoms"; walton-audit REPORT §6).
_WP = ("compendium 10.2, Division of the Whole into its Parts, formalized only in the category file "
       "A_reasoning/2_inductive-reasoning.yml; brought in by the owner's decision of 2026-10-22")
_FS = ("compendium 53, the Full Slippery Slope Argument, formalized only in the category file "
       "A_reasoning/5_casual-reasoning.yml; brought in by the owner's decision of 2026-10-22, with the compendium's "
       "reference as its source and arguments (C0,C2) for its two 0-ary atoms, which are about the series at hand")
_WPT = "template for whole_into_parts (10.2), in our own words (the category file's repeats the book)"
_FST = "template for full_slippery_slope (53), in our own words (the category file's repeats the book)"
ADDITIONS += [
    insert(13, '  accept_all_steps/2: "Opinion runs so that whoever comes to accept one case in the series from %s to %s '
               'will be carried on to accept the next."', ADD, _FST),
    insert(195, '  initial_presumption/1: "At the outset, %s is presumed acceptable."', ADD, _FST),
    insert(204, '  leads_to_next/3: "In the chain of cases from %s through %s to %s, every case brings on the following '
                'one, through causal, precedent or analogical links."', ADD, _FST),
    insert(204, '  led_to_step/2: "Accepting a case in the series from %s to %s will in fact carry people on to the next '
                'one."', ADD, _FST),
    insert(231, '  not_acceptable_step/1: "%s cannot be accepted after all, whatever the initial presumption."', ADD, _FST),
    insert(261, '  part_is/2: "The part %s has %s."', ADD, _WPT),
    insert(262, '  part_whole/5: "%s can have %s only if at least one of %s, %s and %s has it."', ADD, _WPT),
    insert(390, '  whole_is/2: "The whole %s has %s."', ADD, _WPT),
    insert(390, '  whole_of/4: "%s is made up of the parts %s, %s and %s."', ADD, _WPT),
] + [insert(705, text, ADD, _WP, scheme="whole_into_parts") for text in [
    "  - id: whole_into_parts",
    "    meta:",
    "      title: Argument From Division - Division of the Whole into its Parts",
    "      source: >",
    "              Ch. Perelman and L. Olbrechts-Tyteca, The New Rhetoric: A Treatise on Argumentation.",
    "              Notre Dame, Ind.: University of Notre Dame Press, 1969, pp. 231-233,234-241.",
    "    variables: [X,X1,X2,X3,A]",
    "    conclusions:",
    "      - whole_is(X,A)",
    "    premises:",
    "      - whole_of(X,X1,X2,X3)",
    "      - part_whole(X,A,X1,X2,X3)",
    "      - part_is(X1,A)",
    "     ",
]] + [insert(1573, text, ADD, _FS, scheme="full_slippery_slope") for text in [
    "  - id: full_slippery_slope",
    "    meta:",
    "      title: Full Slippery Slope Argument",
    "      source: >",
    "             Douglas Walton, Slippery Slope Arguments. Newport News, Va.: Vale Press, 1992, pp. 200, 203.",
    "    variables: [C0,C1,C2]",
    "    conclusions:",
    "      - not_acceptable_step(C0)",
    "    premises:",
    "      - initial_presumption(C0)",
    "      - leads_to_next(C0,C1,C2)",
    "      - accept_all_steps(C0,C2)",
    "    assumptions:",
    "      - led_to_step(C0,C2)",
    "",
]]
# 2026-10-22: compendium 50, the Precedent Slippery Slope Argument, had no formalization anywhere (upstream included).
# Written for WAG by the owner's decision, from the compendium (p. 340) and the book's ch. 3 version (pp. 116-117):
# - one formula per printed premise, the Related Cases Premise split in two, so that CQ1 (would C0 set a precedent?)
#   and CQ2 (why would each intervening precedent occur?) each have one: the first pair (C0 binds C1) and the chain
#   from C1 to the end case Cn;
# - the intolerable case is taken to be the end of the series, Cn, as a slippery slope needs: the book prints C0 there
#   and in CQ3 (the compendium; the ch. 3 scan is unclear but looks the same), which can also be read as "treating C0
#   as an exception would be intolerable because of where it leads", a reason the chain premises then carry;
# - the conclusion is the negation of case_exception, the premise of the argument for an exceptional case
#   (exceptional), so that the slope meets the argument it counters (p. 117).
_PS = ("compendium 50, the Precedent Slippery Slope Argument, formalized nowhere upstream; written for WAG by the "
       "owner's decision of 2026-10-22, one formula per printed premise (the Related Cases Premise split into the first "
       "pair and the chain), the end case Cn as the intolerable one (the book prints C0; see the comment above), and the "
       "conclusion ¬case_exception(C0), which meets the argument for an exceptional case it counters (p. 117)")
_PST = "template for precedent_slippery_slope (50), in our own words"
ADDITIONS += [
    insert(88, '  claimed_exception/2: "%s is put forward as an exception to the rule %s."', ADD, _PST),
    insert(199, '  intolerable_exception/2: "Making an exception of %s to the rule %s would be intolerable."', ADD, _PST),
    insert(290, '  precedent_chain/3: "From %s to %s runs a chain of cases, each so like the next that an exception for one '
                'commits us to an exception for the next under the rule %s."', ADD, _PST),
    insert(332, '  sets_precedent/3: "Making an exception of %s would commit us to making one of %s as well, since like '
                'cases must be treated alike under the rule %s."', ADD, _PST),
] + [insert(1573, text, ADD, _PS, scheme="precedent_slippery_slope") for text in [
    "  - id: precedent_slippery_slope",
    "    meta:",
    "      title: Precedent Slippery Slope Argument",
    "      source: >",
    "             Douglas Walton, A Pragmatic Theory of Fallacy. Tuscaloosa and London: University of Alabama Press,",
    "             1995, p. 159. Douglas Walton, Slippery Slope Arguments. Newport News, Va.: Vale Press, 1992, pp. 93, 95.",
    "    variables: [C0,C1,Cn,R]",
    "    conclusions:",
    "      - ¬case_exception(C0)",
    "    premises:",
    "      - claimed_exception(C0,R)",
    "      - sets_precedent(C0,C1,R)",
    "      - precedent_chain(C1,Cn,R)",
    "      - intolerable_exception(Cn,R)",
    "",
]]
# 2026-10-22: the modal cause to effect (audit N8). Compendium 28 has a strong and a weak reading (the cause occurs or
# might; the effect will or might follow), and cause_to_effect formalizes only the strong one: it asserts that the cause has
# occurred, so a causal step of a policy not yet adopted had no scheme. Written for WAG by the owner's decision: the
# same causal generalization and exception as cause_to_effect, with may_occur for both the cause and the effect, so
# that hypothetical steps chain (a tax may come in, prices may rise, consumption may fall). The causal premise is not
# weakened: the book's weak reading has a weak generalization too, which the catalogue records as open.
_MOD = ("audit N8: compendium 28's weak reading (the cause occurs or might occur; the effect might occur), which "
        "cause_to_effect does not formalize; written for WAG by the owner's decision of 2026-10-22, with "
        "cause_to_effect's causal premise and exception, and may_occur for the cause and the effect, so that "
        "hypothetical steps chain")
ADDITIONS += [
    insert(207, '  may_occur/1: "An event %s has happened, or could happen."', ADD,
           "template for cause_to_effect_modal (audit N8), in our own words"),
] + [insert(1749, text, ADD, _MOD, scheme="cause_to_effect_modal") for text in [
    "  - id: cause_to_effect_modal",
    "    meta:",
    "      title: Argument from Cause to Effect - Modal Form",
    "      source: >",
    "             Douglas Walton, A Pragmatic Theory of Fallacy. Tuscaloosa and London: University of Alabama Press,",
    "             1995, pp. 140-141.",
    "    variables: [E1,E2]",
    "    conclusions:",
    "      - may_occur(E2)",
    "    premises:",
    "      - may_occur(E1)",
    "      - causes(E1,E2)",
    "    exceptions:",
    "      - interference(E1)",
    "",
]]
# ----------------------------------------------------------------------
# 2026-10-22: the analogy family in two-case form (decisions D001, D028 and
# D029; WAG's docs/proposals/D001-D028-D029.md, version 3, approved by the
# owner after two independent reviews). The book's analogy (7) and its
# practical counterparts (8.1, 8.2) use one letter for what holds in both
# cases, made relative to each case. Here each case has its own claim or
# action, joined by a correspondence premise; the difference exception
# tells against what the argument concludes and names it, sided in the
# practical pair; the book's CQ3 is a counter-analogy that rebuts, so
# more_on_point goes. The practical analogies conclude that the target
# action should (not) be performed, so that they rebut each other and meet
# the practical schemes.
_AN = ("D001 (audit N12): the single proposition A made the premise assert the target's claim of the source case, false "
       "whenever the two claims differ; now a claim in each case (P1, P2) joined by corresponds(P1,P2), similarity between "
       "the two cases, and a difference exception that tells against the claim carried over and names it. The book's CQ3, "
       "a case like the source in which the claim failed, is a counter-analogy that rebuts, so more_on_point goes. Owner "
       "decision of 2026-10-22 (proposal D001-D028-D029, version 3)")
_PA = ("D028, D029: the book's practical analogies use one action letter made relative to each situation; now an action in "
       "each situation (X1, X2) joined by corresponds(X1,X2), and the conclusion that the target action should (not) be "
       "performed, so that the two rebut each other and meet the practical schemes (carry_out_right and carry_out_wrong met "
       "nothing). The book prints no questions for them; they get a difference exception, sided: against the action in "
       "the positive, in its favour in the negative. Owner decision of 2026-10-22 (proposal D001-D028-D029, version 3)")
_ANT = "template for the analogy family's two-case form (D001, D028, D029), in our own words"
_RW = ("the template nearly repeated the book's premise and had a stray comma; rewritten in our own words for the "
       "two-case form (D028, D029)")
ANALOGY = [
    insert(103, '  corresponds/2: "In the other case, the counterpart of %s is %s."', OWN, _ANT),
    insert(115, '  difference_against/3: "%s and %s differ in a way that tells against %s."', OWN, _ANT),
    insert(115, '  difference_for/3: "%s and %s differ in a way that tells in favour of %s."', OWN, _ANT),
    dict(op="set", line=321, before='  right_to_do/2: "The right thing to do in %s, was to carry out action %s."',
         after='  right_to_do/2: "In %s, %s was the right course."', category=OWN, reason=_RW),
    dict(op="set", line=402, before='  wrong_to_do/2: "The wrong thing to do in %s, was to carry out action %s."',
         after='  wrong_to_do/2: "In %s, %s was the wrong course."', category=OWN, reason=_RW),
    sub(646, "[A1,A2,X]", "[A1,A2,X1,X2]", OWN, _PA),
    sub(648, "carry_out_right(A2,X)", "should_be_performed(X2)", OWN, _PA),
    sub(650, "right_to_do(A1,X)", "right_to_do(A1,X1)", OWN, _PA),
    insert(651, "      - corresponds(X1,X2)", OWN, _PA),
    insert(651, "    exceptions:", OWN, _PA),
    insert(651, "      - difference_against(A1,A2,X2)", OWN, _PA),
    sub(658, "[A1,A2,X]", "[A1,A2,X1,X2]", OWN, _PA),
    sub(660, "carry_out_wrong(A2,X)", "¬should_be_performed(X2)", OWN, _PA),
    sub(662, "wrong_to_do(A1,X)", "wrong_to_do(A1,X1)", OWN, _PA),
    insert(663, "      - corresponds(X1,X2)", OWN, _PA),
    insert(663, "    exceptions:", OWN, _PA),
    insert(663, "      - difference_for(A1,A2,X2)", OWN, _PA),
    sub(1719, "[A,C]", "[P1,P2,C1,C2]", OWN, _AN),
    sub(1720, "[A]", "[P2]", OWN, _AN),
    sub(1722, "similar_case(C)", "similar_to(C1,C2)", OWN, _AN),
    sub(1723, "in_case(A,C)", "in_case(P1,C1)", OWN, _AN),
    insert(1723, "      - corresponds(P1,P2)", OWN, _AN),
    sub(1725, "relevant_differences(C)", "difference_against(C1,C2,P2)", OWN, _AN),
    delete(1726, "      - more_on_point(A,C)", OWN, _AN),
]
# ----------------------------------------------------------------------
# 2026-10-23: sided exceptions for the consequence schemes (decisions D055
# and D059; WAG's docs/proposals/D055-D059.md, version 5, approved by the
# owner after four independent reviews and a final check). The book's
# 33/CQ3 had one formula, other_consequences(A), shared by the arguments
# for and against an action, so that one argument that it held defeated
# every consequence argument about the action on both sides. Each scheme
# now has an exception on its own side that names the consequence it
# cites: an argument for A is defeated by bad consequences that outweigh
# its G, one against A by good ones that outweigh its G (or B). The
# prudential form's likelihood assumption names the consequence too, and
# it concludes that X should be done, so that it meets the practical
# schemes about X. Templates are our own; other_consequences/1,
# prudential/1 and strongly_occur/1 are left as orphan templates.
_SE = ("D055: the exception other_consequences(A), shared by the arguments for and against A, let one argument "
       "that opposite consequences outweigh defeat every consequence argument about A on both sides; now an exception "
       "on the scheme's own side that names the consequence it cites, so that it defeats only the argument it is "
       "about. Owner decision of 2026-10-23 (proposal D055-D059, version 5)")
_PR = ("D055, D059: the prudential form's likelihood assumption named only the action, so two warnings about one "
       "action shared it; its conclusion prudential(X) met no other scheme. Now strongly_occur(X,C), the sided "
       "exception bad_outweighs(X,C), and the conclusion should_be_performed(X), which meets the practical schemes "
       "about X. Owner decision of 2026-10-23 (proposal D055-D059, version 5)")
_SET = "template for the consequence schemes' sided exceptions (D055, D059), in our own words"
CONSEQUENCES = [
    insert(49, '  bad_outweighs/2: "The action %s has bad consequences that outweigh %s."', OWN, _SET),
    insert(152, '  good_outweighs/2: "The action %s has good consequences that outweigh %s."', OWN, _SET),
    insert(357, '  strongly_occur/2: "If %s is not done, %s is likely to follow."', OWN, _SET),
    sub(1289, "prudential(X)", "should_be_performed(X)", OWN, _PR),
    sub(1294, "other_consequences(X)", "bad_outweighs(X,C)", OWN, _PR),
    sub(1296, "strongly_occur(X)", "strongly_occur(X,C)", OWN, _PR),
    sub(1896, "other_consequences(A)", "good_outweighs(A,G)", OWN, _SE, scheme="negative_consequences"),
    sub(1897, "other_consequences(A)", "good_outweighs(A,B)", OWN, _SE, scheme="negative_consequences_reasoning"),
    sub(1925, "other_consequences(A)", "bad_outweighs(A,G)", OWN, _SE, scheme="positive_consequences"),
]
# D084 is an executable-vocabulary migration only. The English word "is"
# must not be globally renamed; only these two formulas and their key change.
_IS = ("D084: is/2 is reserved for GoCHR assignment; use is_a/2 for the ordinary "
       "two-place predicate, preserving its argument order and English wording. "
       "No coextensivity premise or other source reinterpretation is added.")
D084 = [
    sub(200, "  is/2:", "  is_a/2:", OWN, _IS),
    sub(933, "is(M,Q)", "is_a(M,Q)", OWN, _IS, scheme="group_2"),
    sub(1584, "is(W,D)", "is_a(W,D)", OWN, _IS, scheme="rule_physical_world_1"),
]
# ----------------------------------------------------------------------
# 2026-11-24: practical reasoning (decisions D004, D005, D030, D063, D064,
# D070 and D075, taken under the owner's standing rule of 2026-11-22, and
# the owner's D088-D091 of 2026-11-24; WAG's docs/proposals/D004-D075.md,
# version 3, after two independent reviews). Practical reasoning 1 and 2
# state the agent's goal, goal_of_agent(P,G), and the conflicting goal
# scoped to the agent, incompatible_goal(P,G); the goal's possibility and
# the agent's are apart (possible_goal(G), possible_bring_about(P,A)); the
# three "another action would do better" exceptions name the agent; the
# side-effect exception becomes the claim that A's bad consequences
# outweigh G, D055's bad_outweighs(A,G), a plain side effect being a
# rebuttal (WAG's reading of the source's side-effect exception). The
# necessary- and sufficient-condition schemes take the schemes library's
# repair (the agent P in each premise, the set of means S, G for the goal),
# with the best-choice reading (a strictly better means defeats the
# recommendation; the sufficient scheme has no mere-alternative exception;
# the necessary scheme's objection is that the goal can be reached without
# any means of the set), bad_outweighs(X,G) and incompatible_goal(P,G), and
# conclude should_be_performed(X); practical inference takes the same
# formulas, keeps its own incompatible_consequences, scoped, and concludes
# should_be_performed(A). Three answer schemes conclude exceptions: C003's
# pair, a consequence of the other sign that matters more (one of them is
# also the side effect that outweighs), and another means that does better
# for the same agent. Templates are our own, and read right with plural
# agents. Templates left unused are listed as orphans by the gate.
_PRV = "proposal D004-D075, version 3"
_STD = "Decided under the owner's standing rule of 2026-11-22 and the owner's answers of 2026-11-24 (" + _PRV + ")"
_PG = ("D005: practical reasoning states the agent's goal, goal_of_agent(P,G), which no formula stated; D004: the "
       "conflicting-goal exception is scoped to the agent and the goal, in both schemes, for one formula; D088: the "
       "goal's possibility and the agent's are two claims, possible_goal(G) and possible_bring_about(P,A); D089: the "
       "exceptions that another action would do better name the agent; D070, D091: the side-effect exception "
       "side_effects(A,S1) let any side effect defeat the argument however small, and is now the claim that A's bad "
       "consequences outweigh G, D055's bad_outweighs(A,G), a plain side effect being a rebuttal. " + _STD)
_NC = ("D030, D090: the condition schemes' agent P and other goal A2 were in no premise, and possible_action(A) was "
       "about the goal; now, as the schemes library repairs them, the agent in each premise, the set of means S apart "
       "from the chosen means X, G for the goal, possible_goal(G) and possible_bring_about(P,X); the best-choice "
       "reading, a strictly better means defeating the recommendation, realize_more_effectively(P,G,X), and the "
       "objection that the goal can be reached without any means of the set, goal_achievable_without_any(P,G,S); "
       "D091: the side effect is bad_outweighs(X,G); D004: the conflicting goal incompatible_goal(P,G); D063: they "
       "conclude should_be_performed(X), which meets the practical schemes. " + _STD)
_SC = ("D030, D090 for 22.3, the necessary-condition schema's twin: the same repair; its alternatives premise was the "
       "necessary-condition one, where the book's ch. 3 (p. 96) says each means would be enough, and it has no "
       "mere-alternative exception, which its own premise granted. " + _STD)
_PI = ("D063: practical inference concluded carry_out_action(A), which no practical scheme meets; now "
       "should_be_performed(A); D091: it takes practical reasoning's goal premise, possibility and exceptions, and "
       "keeps its own objection that the action works against its goal, scoped to the agent. " + _STD)
_AW = ("D064, D075: candidate C003's answer schemes, which conclude the consequence schemes' sided exceptions (D055) "
       "from a consequence of the other sign that matters more; bad_outweighs_good is also D070's side effect that "
       "outweighs. " + _STD)
_BM = ("D075, D089: the answer scheme for another means that does better, concluding realize_more_effectively(P,G,A), "
       "the agent bound by the answered argument's goal premise and able to take the other means. " + _STD)
_PT = ("template for practical reasoning's agent-scoped formulas and the answer schemes (D004, D005, D030, D064, "
       "D075, D088-D091), in our own words")
_AT = "template for the answer schemes (D064, D075, D089), in our own words"
PRACTICAL = [
    insert(11, '  acceptable_action/2: "For %s, %s is an acceptable thing to do."', OWN, _PT),
    insert(29, '  alternative_action/3: "%s can reasonably hold that at least one of the means %s is needed to bring '
               'about %s."', OWN, _PT),
    insert(29, '  alternative_action_sufficient/3: "%s can reasonably hold that each of the means %s would be enough '
               'to bring about %s."', OWN, _PT),
    insert(60, '  bring_about_more_effectively/3: "There is a way for %s to reach the state %s more effectively than '
               '%s."', OWN, _PT),
    insert(144, '  goal_achievable_without_any/3: "%s could reach %s without using any of the means %s."', OWN, _PT),
    insert(146, '  goal_of_agent/2: "One of the goals of %s is %s."', OWN, _PT),
    insert(185, '  incompatible_consequences/3: "For %s, %s would have consequences that work against %s."', OWN, _PT),
    insert(186, '  incompatible_goal/2: "Another goal of %s is incompatible with %s."', OWN, _PT),
    insert(206, '  matters_more/2: "%s matters more than %s."', ADD, _AT),
    insert(216, '  more_acceptable_bringing/3: "%s would rather bring about %s than leave %s undone."', OWN, _PT),
    insert(217, '  more_effective_means/4: "For %s, %s would realize %s more effectively than %s: more surely, sooner '
                'or at lower cost."', ADD, _AT),
    insert(227, '  necessary_action/4: "%s chose %s, among the means %s, as an acceptable or the best means needed '
                'for %s."', OWN, _PT),
    insert(290, '  practicality_action/2: "As far as %s can tell, nothing that cannot be changed stands in the way of '
                'bringing about %s."', OWN, _PT),
    insert(296, '  promote_more_effectively/3: "There is a way for %s to promote the value %s more effectively than '
                '%s."', OWN, _PT),
    insert(304, '  realize_more_effectively/3: "There is a way for %s to realize the goal %s more effectively than '
                '%s."', OWN, _PT),
    insert(362, '  sufficient_action/4: "%s chose %s, among the means %s, as an acceptable or the best means that '
                'would be enough for %s."', OWN, _PT),
    # practical_inference (22.1)
    sub(949, "[A,G]", "[A,G,P]", OWN, _PI),
    sub(951, "carry_out_action(A)", "should_be_performed(A)", OWN, _PI),
    sub(953, "have_goal(G)", "goal_of_agent(P,G)", OWN, _PI),
    sub(956, "other_goals_conflict(G)", "incompatible_goal(P,G)", OWN, _PI),
    sub(957, "more_efficient_alternative_actions(A,G)", "realize_more_effectively(P,G,A)", OWN, _PI),
    sub(958, "incompatible_consequences(A,G)", "bad_outweighs(A,G)", OWN, _PI),
    insert(958, "      - incompatible_consequences(P,A,G)", OWN, _PI),
    sub(960, "possible_action(A)", "possible_bring_about(P,A)", OWN, _PI),
    # practical_necessary_condition (22.2)
    sub(973, "[X,A,A2,P]", "[X,G,P,S]", OWN, _NC),
    sub(975, "bringing_about_action(X)", "should_be_performed(X)", OWN, _NC),
    sub(977, "goal_is_action(A)", "goal_of_agent(P,G)", OWN, _NC),
    sub(978, "alternative_action(X,A)", "alternative_action(P,S,G)", OWN, _NC),
    sub(979, "necessary_action(X,A)", "necessary_action(P,X,S,G)", OWN, _NC),
    sub(980, "practicality_action(X)", "practicality_action(P,X)", OWN, _NC),
    sub(981, "more_acceptable_bringing(A,X)", "more_acceptable_bringing(P,G,X)", OWN, _NC),
    sub(983, "alternative_means(A,X)", "realize_more_effectively(P,G,X)", OWN, _NC),
    insert(983, "      - goal_achievable_without_any(P,G,S)", OWN, _NC),
    sub(984, "side_effect_action(P,X)", "bad_outweighs(X,G)", OWN, _NC),
    sub(985, "conflict_goals(P,A2,A)", "incompatible_goal(P,G)", OWN, _NC),
    sub(987, "possible_action(A)", "possible_goal(G)", OWN, _NC),
    sub(988, "acceptable_action(X)", "acceptable_action(P,X)", OWN, _NC),
    sub(989, "possible_agent(X,P)", "possible_bring_about(P,X)", OWN, _NC),
    # practical_sufficient_condition (22.3)
    sub(1001, "[X,A,A2,P]", "[X,G,P,S]", OWN, _SC),
    sub(1003, "bringing_about_action(X)", "should_be_performed(X)", OWN, _SC),
    sub(1005, "goal_is_action(A)", "goal_of_agent(P,G)", OWN, _SC),
    sub(1006, "alternative_action(X,A)", "alternative_action_sufficient(P,S,G)", OWN, _SC),
    sub(1007, "sufficient_action(X,A)", "sufficient_action(P,X,S,G)", OWN, _SC),
    sub(1008, "practicality_action(X)", "practicality_action(P,X)", OWN, _SC),
    sub(1009, "more_acceptable_bringing(A,X)", "more_acceptable_bringing(P,G,X)", OWN, _SC),
    sub(1011, "alternative_means(A,X)", "realize_more_effectively(P,G,X)", OWN, _SC),
    sub(1012, "side_effect_action(P,X)", "bad_outweighs(X,G)", OWN, _SC),
    sub(1013, "conflict_goals(P,A2,A)", "incompatible_goal(P,G)", OWN, _SC),
    sub(1015, "possible_action(A)", "possible_goal(G)", OWN, _SC),
    sub(1016, "acceptable_action(X)", "acceptable_action(P,X)", OWN, _SC),
    sub(1017, "possible_agent(X,P)", "possible_bring_about(P,X)", OWN, _SC),
    # practical_reasoning1 (22.4)
    sub(1935, "[A,S1,S2,G,V]", "[A,S1,S2,G,V,P]", OWN, _PG),
    insert(1938, "      - goal_of_agent(P,G)", OWN, _PG),
    sub(1946, "possible(A)", "possible_bring_about(P,A)", OWN, _PG),
    sub(1948, "bring_about_more_effectively(S2,A)", "bring_about_more_effectively(P,S2,A)", OWN, _PG),
    sub(1949, "realize_more_effectively(G,A)", "realize_more_effectively(P,G,A)", OWN, _PG),
    sub(1950, "promote_more_effectively(V,A)", "promote_more_effectively(P,V,A)", OWN, _PG),
    sub(1951, "side_effects(A,S1)", "bad_outweighs(A,G)", OWN, _PG),
    insert(1951, "      - incompatible_goal(P,G)", OWN, _PG),
    # practical_reasoning2 (22.1)
    sub(1959, "[A,S1,S2,G]", "[A,S1,S2,G,P]", OWN, _PG),
    insert(1962, "      - goal_of_agent(P,G)", OWN, _PG),
    sub(1967, "possible(A)", "possible_bring_about(P,A)", OWN, _PG),
    sub(1968, "possible(G)", "possible_goal(G)", OWN, _PG),
    sub(1970, "bring_about_more_effectively(S2,A)", "bring_about_more_effectively(P,S2,A)", OWN, _PG),
    sub(1971, "realize_more_effectively(G,A)", "realize_more_effectively(P,G,A)", OWN, _PG),
    sub(1973, "side_effects(A,S1)", "bad_outweighs(A,G)", OWN, _PG),
    sub(1974, "incompatible_goal(G)", "incompatible_goal(P,G)", OWN, _PG),
] + [insert(1926, text, ADD, _AW, scheme=sid) for sid, text in [
    ("bad_outweighs_good", "  - id: bad_outweighs_good"),
    ("bad_outweighs_good", "    meta:"),
    ("bad_outweighs_good", "      title: Weighing a Bad Consequence against a Good One"),
    ("bad_outweighs_good", "      source: >"),
    ("bad_outweighs_good", "        WAG's answer scheme (decisions D064 and D075; candidate C003, docs/candidates.md),"),
    ("bad_outweighs_good", "        after Walton's comparative weighing of good and bad consequences: Douglas Walton,"),
    ("bad_outweighs_good", "        The New Dialectic: Conversational Contexts of Argument. University of Toronto Press,"),
    ("bad_outweighs_good", "        1998, pp. 159, 170. Not in the compendium."),
    ("bad_outweighs_good", "    variables: [A,H,G]"),
    ("bad_outweighs_good", "    conclusions:"),
    ("bad_outweighs_good", "      - bad_outweighs(A,G)"),
    ("bad_outweighs_good", "    premises:"),
    ("bad_outweighs_good", "      - brings_about(A,H)"),
    ("bad_outweighs_good", "      - bad(H)"),
    ("bad_outweighs_good", "      - matters_more(H,G)"),
    ("bad_outweighs_good", ""),
    ("good_outweighs_bad", "  - id: good_outweighs_bad"),
    ("good_outweighs_bad", "    meta:"),
    ("good_outweighs_bad", "      title: Weighing a Good Consequence against a Bad One"),
    ("good_outweighs_bad", "      source: >"),
    ("good_outweighs_bad", "        WAG's answer scheme (decisions D064 and D075; candidate C003, docs/candidates.md),"),
    ("good_outweighs_bad", "        after Walton's comparative weighing of good and bad consequences: Douglas Walton,"),
    ("good_outweighs_bad", "        The New Dialectic: Conversational Contexts of Argument. University of Toronto Press,"),
    ("good_outweighs_bad", "        1998, pp. 159, 170. Not in the compendium."),
    ("good_outweighs_bad", "    variables: [A,H,G]"),
    ("good_outweighs_bad", "    conclusions:"),
    ("good_outweighs_bad", "      - good_outweighs(A,G)"),
    ("good_outweighs_bad", "    premises:"),
    ("good_outweighs_bad", "      - brings_about(A,H)"),
    ("good_outweighs_bad", "      - good(H)"),
    ("good_outweighs_bad", "      - matters_more(H,G)"),
    ("good_outweighs_bad", ""),
]] + [insert(1975, text, ADD, _BM, scheme="better_means") for text in [
    "  - id: better_means",
    "    meta:",
    "      title: Argument from a Better Means",
    "      source: >",
    "        WAG's answer scheme (decisions D075 and D089), the sketch better_means of WAG's review of",
    "        2026-10-15 (part 6, §4), repaired; after the book's questions on other means and efficiency",
    "        (Walton, Reed and Macagno, Argumentation Schemes, 2008: 22.1 and 22.4, and ch. 3, p. 96).",
    "        Not in the compendium.",
    "    variables: [A,A2,G,P]",
    "    conclusions:",
    "      - realize_more_effectively(P,G,A)",
    "    premises:",
    "      - goal_of_agent(P,G)",
    "      - possible_bring_about(P,A2)",
    "      - brings_about(A2,G)",
    "      - more_effective_means(P,A2,G,A)",
    "",
]]

# ----------------------------------------------------------------------
# 2026-11-25: the consequences (decisions D008, D065, D066, D069, D072 and
# D074, taken under the owner's standing rule of 2026-11-22 and refined by
# the owner on 2026-11-25; WAG's docs/proposals/D008-D074.md, version 5 as
# amended, after independent reviews of versions 1 and 2, a check of version
# 3, a review of version 4's application, the owner's answer on D053, D074
# and D008, and a check of version 5 and its application). The modal variants of 33.1
# and 33.2 conclude may_be_worth_performing(A,G) and may_be_unwise_to_perform(A,G)
# from may_bring_about(A,G), and meet should_be_performed(A) only through a
# bridge, one per side, whose premise matters_to_decision(A,G) its arguer
# supports and whose exception worth_finding_out_first(A,G) is the critic's
# (D008). 33.1 and 33.2 and their modal variants gain too_slight(A,G),
# neutral as to polarity (D053, the owner's declaration), and the sided
# bearer pair, gain_discounted_by_bearer(A,G) for A and
# harm_discounted_by_bearer(A,G) against it (D065); 33.4 gains
# fails_to_avert(X,C) (D069). D074's objection is an undercutter of the
# specific argument, not a formula, so 33.3 does not change. harm_reduction is
# WAG's argument from what happens anyway (D072). Templates are our own.
_C3V = "proposal D008-D074, version 5"
_C3 = ("Decided under the owner's standing rule of 2026-11-22, refined by the owner on 2026-11-25 (" + _C3V + ")")
_MOD = ("D008: a consequence the claim says only may follow cannot fill brings_about(A,G); the modal variant keeps "
        "the modality in its premise and its conclusion, which names the consequence, and meets the thesis only "
        "through its bridge. " + _C3)
_BR = ("D008: the bridge from a modal conclusion to should_be_performed(A) or its negation, with a premise its "
       "arguer supports (the chance matters, given what G would be) and an exception of its own (it is worth "
       "finding out first), both naming A and G; an entry condition, not a weight. " + _C3)
_HR = ("D072: the argument from what happens anyway: E happens whether or not A is done, and A makes each "
       "occurrence less harmful; its exceptions, a course open to whoever would do A could prevent E, and the harm "
       "overall would not fall. " + _C3)
_EX = ("D065: the consequence schemes gain too_slight(A,G) (how serious), neutral as to polarity (D053, declared "
       "by the owner), and the bearer exception of their side (on whom), a sided flip. " + _C3)
_P33 = "D069: the prudential form (33.4) gains fails_to_avert(X,C), the critic's to support. " + _C3
_TA = "template for the consequences' new formulas (D008, D065, D069, D072), in our own words"
CONSEQUENCES_C3 = [
    insert(138, '  fails_to_avert/2: "Doing %s would fail to avert %s."', OWN, _TA),
    insert(142, '  gain_discounted_by_bearer/2: "In deciding on action %s, the gain %s counts for less because of whom it would go to."', OWN, _TA),
    insert(164, '  happens_anyway/2: "Whether or not %s is done, %s will happen."', ADD, _TA),
    insert(164, '  harm_discounted_by_bearer/2: "In deciding on action %s, the harm %s counts for less because of whom it would fall on."', OWN, _TA),
    insert(205, '  less_harmful_per_occurrence/2: "Doing %s would make each occurrence of %s less harmful."', ADD, _TA),
    insert(206, '  matters_to_decision/2: "The chance that action %s brings about %s is large enough, given what that consequence would be, to bear on whether the action should be performed."', ADD, _TA),
    insert(206, '  may_be_unwise_to_perform/2: "Action %s may be unwise to perform because of %s."', ADD, _TA),
    insert(206, '  may_be_worth_performing/2: "Action %s may be worth performing for the sake of %s."', ADD, _TA),
    insert(206, '  may_bring_about/2: "The action %s may bring about %s."', ADD, _TA),
    insert(230, '  no_net_reduction/2: "Doing %s would not lower the harm that %s does overall."', ADD, _TA),
    insert(295, '  preventable_otherwise/2: "A course open to whoever would do %s could prevent %s."', ADD, _TA),
    insert(370, '  too_slight/2: "In deciding on action %s, %s is too slight a consequence to count."', OWN, _TA),
    insert(392, '  worth_finding_out_first/2: "It is worth finding out first whether action %s would bring about %s, and until then that possibility should not count in deciding on the action: it can be found out in time, reliably enough to settle the question, at a cost and risk worth bearing."', ADD, _TA),
    # negative_consequences_prudential (33.4)
    insert(1294, "      - fails_to_avert(X,C)", OWN, _P33, scheme="negative_consequences_prudential"),
    # negative_consequences (33.2)
    insert(1896, "      - too_slight(A,G)", OWN, _EX, scheme="negative_consequences"),
    insert(1896, "      - harm_discounted_by_bearer(A,G)", OWN, _EX, scheme="negative_consequences"),
    # positive_consequences (33.1)
    insert(1925, "      - too_slight(A,G)", OWN, _EX, scheme="positive_consequences"),
    insert(1925, "      - gain_discounted_by_bearer(A,G)", OWN, _EX, scheme="positive_consequences"),
]
CONSEQUENCES_C3 += [insert(1926, text, ADD, _MOD, scheme='positive_consequences_modal') for text in [
    '  - id: positive_consequences_modal',
    '    meta:',
    '      title: Argument from Possible Positive Consequences',
    '      source: >',
    "        WAG's modal variant of the argument from positive consequences (decision D008), after Douglas",
    '        Walton, A Pragmatic Theory of Fallacy, The University of Alabama Press, Tuscaloosa and London, 1995,',
    '        pp. 155-156, and the questions on consequences in Walton, Reed and Macagno, Argumentation Schemes,',
    '        2008, pp. 332-333, which allow that a consequence will, may or must occur.',
    '    variables: [A,G]',
    '    conclusions:',
    '      - may_be_worth_performing(A,G)',
    '    premises:',
    '      - may_bring_about(A,G)',
    '      - good(G)',
    '    exceptions:',
    '      - bad_outweighs(A,G)',
    '      - too_slight(A,G)',
    '      - gain_discounted_by_bearer(A,G)',
    '',
]]
CONSEQUENCES_C3 += [insert(1926, text, ADD, _MOD, scheme='negative_consequences_modal') for text in [
    '  - id: negative_consequences_modal',
    '    meta:',
    '      title: Argument from Possible Negative Consequences',
    '      source: >',
    "        WAG's modal variant of the argument from negative consequences (decision D008), after Douglas",
    '        Walton, A Pragmatic Theory of Fallacy, The University of Alabama Press, Tuscaloosa and London, 1995,',
    '        pp. 155-156, and the questions on consequences in Walton, Reed and Macagno, Argumentation Schemes,',
    '        2008, pp. 332-333, which allow that a consequence will, may or must occur.',
    '    variables: [A,G]',
    '    conclusions:',
    '      - may_be_unwise_to_perform(A,G)',
    '    premises:',
    '      - may_bring_about(A,G)',
    '      - bad(G)',
    '    exceptions:',
    '      - good_outweighs(A,G)',
    '      - too_slight(A,G)',
    '      - harm_discounted_by_bearer(A,G)',
    '',
]]
CONSEQUENCES_C3 += [insert(1926, text, ADD, _BR, scheme='bridge_from_possible_good') for text in [
    '  - id: bridge_from_possible_good',
    '    meta:',
    '      title: From a Possible Good Consequence to the Action (bridge)',
    '      source: >',
    "        WAG's bridge (decision D008, refined 2026-11-25), on the pattern of decisions D011 and D063: an",
    '        explicit warrant, with a premise its arguer supports and an exception of its own, from the modal',
    '        conclusion of positive_consequences_modal to the recommendation. Not in the compendium.',
    '    variables: [A,G]',
    '    conclusions:',
    '      - should_be_performed(A)',
    '    premises:',
    '      - may_be_worth_performing(A,G)',
    '      - matters_to_decision(A,G)',
    '    exceptions:',
    '      - worth_finding_out_first(A,G)',
    '',
]]
CONSEQUENCES_C3 += [insert(1926, text, ADD, _BR, scheme='bridge_from_possible_harm') for text in [
    '  - id: bridge_from_possible_harm',
    '    meta:',
    '      title: From a Possible Bad Consequence to Not Acting (bridge)',
    '      source: >',
    "        WAG's bridge (decision D008, refined 2026-11-25), on the pattern of decisions D011 and D063: an",
    '        explicit warrant, with a premise its arguer supports and an exception of its own, from the modal',
    '        conclusion of negative_consequences_modal to the rejection. Not in the compendium.',
    '    variables: [A,G]',
    '    conclusions:',
    '      - ¬should_be_performed(A)',
    '    premises:',
    '      - may_be_unwise_to_perform(A,G)',
    '      - matters_to_decision(A,G)',
    '    exceptions:',
    '      - worth_finding_out_first(A,G)',
    '',
]]
CONSEQUENCES_C3 += [insert(1926, text, ADD, _HR, scheme='harm_reduction') for text in [
    '  - id: harm_reduction',
    '    meta:',
    '      title: Argument from What Happens Anyway (harm reduction)',
    '      source: >',
    "        WAG's scheme (decision D072, refined 2026-11-25; candidate C022), not in the compendium: an outcome",
    '        that happens whether or not the action is done, made less harmful each time by the action.',
    '    variables: [A,E]',
    '    conclusions:',
    '      - should_be_performed(A)',
    '    premises:',
    '      - happens_anyway(A,E)',
    '      - less_harmful_per_occurrence(A,E)',
    '    exceptions:',
    '      - preventable_otherwise(A,E)',
    '      - no_net_reduction(A,E)',
    '',
]]

# ----------------------------------------------------------------------
# 2026-11-26: the rest of the first family (decisions D022, D023, D031,
# D033, D060, D062 and D063, taken under the owner's standing rule of
# 2026-11-22, and D093, found in drafting and in the review of the
# proposal's first version, decided under the owner's instruction of
# 2026-11-25 to go with the recommended choices; WAG's
# docs/proposals/D022-D093.md, version 2, after independent reviews). The
# recommendations to the one addressed conclude should_be_performed(A) or
# its negation (D063); threat names the threatened consequence (D060);
# danger concludes about the action (D062); conclusions that name an agent
# keep it and meet the recommendation through a bridge whose premise its
# arguer supports (D063); the commitment form of sunk costs (D031); waste's
# reassessment (D033); end and means, negative and graded (D022), with
# borrowed questions (D023); and the repairs of D093. Templates are our own.
_C4V = "proposal D022-D093"
_C4 = "Decided under the owner's standing rule of 2026-11-22 (" + _C4V + ")"
_C4N = "Decided under the owner's instruction of 2026-11-25 to go with the recommended choices (" + _C4V + ")"
_D063 = ("D063: a recommendation to the one addressed concludes should_be_performed(A) or its negation, the claim "
         "the consequence and practical-reasoning schemes conclude, so that it meets them. " + _C4)
_D060 = "D060: the threat names the threatened consequence C where the book does (35). " + _C4
_D062 = "D062: danger concludes about the action, not the danger (37). " + _C4
_D022 = "D022: a variant of end and means 1, one reading of 22.6.1. " + _C4
_D022G = ("D022: a variant of end and means 1, the negative reading of 22.6.1; its exception borrows the "
          "question of the opposite value, as end and means 1 does (D093(g)). " + _C4 + "; D093: " + _C4N)
_D023 = "D023: a question borrowed from a related scheme, its source recorded in the proposal. " + _C4
_D031 = "D031: the commitment form of sunk costs (25), a scheme of its own. " + _C4
_D033 = "D033: the reassessment from now on (24, CQ2), an exception, the critic's. " + _C4
_D093 = ("D093: found in drafting step C4 and in the review of its first version: practical reasoning's "
         "formulas for the goal and the questions, the goal's possibility, and the templates of the changed "
         "schemes. " + _C4N)
_BR = ("D063: the bridge from a conclusion that names an agent to should_be_performed(A), with a premise its "
       "arguer supports, deliberating_agent(P,A), for the exception D063's text names (D093(e)); the "
       "continuing bridge asks practical reasoning's questions of the means it chooses (D093(f)). " + _C4 + "; "
       "D093: " + _C4N)
_TA = "template for the formulas of proposal D022-D093, in our own words"
PRACTICAL_C4 = [
    sub(40, 'I hereby assert that in fact I will see to it that %s occurs if you bring about %s.', 'I will bring about %[2]s if you go ahead with %[1]s.', OWN, _D060 + " The template, in our own words."),
    sub(250, 'If the respondent bring about %s then %s will occur.', 'If the respondent goes ahead with %s, then %s will occur.', OWN, _D062 + " The template, in our own words."),
    sub(252, 'But the only way for you to prevent %s is bring about %s.', 'The only way for you to prevent %s is %s.', OWN, _D093 + " The template, in our own words."),
    sub(260, 'Therefore, %s ought to continue trying to realize %s.', '%s ought to continue trying to realize %s.', OWN, _D093 + " The template, in our own words."),
    sub(295, 'Therefore, you ought to prevent %s if possible.', 'You ought to prevent %s if you can.', OWN, _D093 + " The template, in our own words."),
    sub(344, 'As %s sets the situation, %s is a necessary or sufficient condition for carrying out %s, and tells %s this.', 'In the view of %s, %s would be a necessary or sufficient condition for realizing %s, a view reported to %s.', OWN, _D093 + " The template, in our own words."),
    sub(353, 'If %s stops trying to realize %s now, all previous efforts will be wasted.', 'If %s stopped trying to realize %s now, all the previous efforts would be wasted.', OWN, _D093 + " The template, in our own words."),
    sub(367, '%s intends to realize %s, and tells %s this.', '%s, intending to realize %s, told %s so.', OWN, _D093 + " The template, in our own words."),
    sub(390, "If all %s 's previous attempts to realize %s are wasted, that would be a bad thing.", 'If all the previous efforts of %s to realize %s were wasted, that would be a bad thing.', OWN, _D093 + " The template, in our own words."),
    insert(87, '  choice_at/2: "%s, there is a choice between %s and not doing so."', ADD, _TA),
    insert(88, '  cited_bad_consequences/2: "If you go ahead with %s, the bad consequence cited, %s, will follow."', OWN, _TA),
    insert(98, '  continues_trying/2: "%s would continue the effort to realize %s."', ADD, _TA),
    insert(112, '  deliberating_agent/2: "It falls to %s to decide whether to go ahead with %s."', ADD, _TA),
    insert(205, '  less_bad_as_means/2: "Being a means to the good end %[2]s would make %[1]s less bad."', ADD, _TA),
    insert(207, '  means_bad_outweighs/2: "As a means to the good end %[2]s, %[1]s would have bad consequences that matter more than that end."', OWN, _TA),
    insert(208, '  means_good_outweighs/2: "As a means to the bad end %[2]s, %[1]s would have good consequences that matter more than that end."', ADD, _TA),
    insert(277, '  position_to_bring_about/1: "I am in a position to bring about %s."', OWN, _TA),
    insert(290, '  precommitted/4: "What %[1]s did or undertook %[3]s is a commitment, binding %[4]s, to %[2]s."', ADD, _TA),
    insert(310, '  reassessment_against_continuing/2: "Leaving aside past losses that cannot be recovered, a reassessment of the costs and benefits from now on goes against %s continuing to try to realize %s."', OWN, _TA),
    sub(1343, 'ought_to_bring_about(X)', 'should_be_performed(X)', OWN, _D063, scheme='fear'),
    sub(1357, 'should_not(Y)', '¬should_be_performed(X)', OWN, _D062, scheme='danger'),
    sub(1318, 'not_bring_about(X)', '¬should_be_performed(X)', OWN, _D063, scheme='threat'),
    sub(1320, 'cited_bad_consequences(X)', 'cited_bad_consequences(X,C)', OWN, _D060, scheme='threat'),
    sub(1321, 'position_to_know(X)', 'position_to_bring_about(C)', OWN, _D060, scheme='threat'),
    sub(1331, 'do_other(X)', 'should_be_performed(X)', OWN, _D063, scheme='ad_baculum'),
    sub(1305, 'do_other(A)', 'should_be_performed(A)', OWN, _D063, scheme='pragmatic_alternative'),
    sub(525, 'carry_out_action(X)', 'should_be_performed(X)', OWN, _D063, scheme='appeal_to_vanity_ad_populum'),
    sub(1031, 'person_goal(P,G)', 'goal_of_agent(P,G)', OWN, _D093, scheme='practical_goal'),
    sub(1080, 'should_carry_out(A,Y)', 'should_do(A,Y)', OWN, _D063, scheme='two_person_practical'),
    sub(1085, 'alternative_means(A,X)', 'realize_more_effectively(A,X,Y)', OWN, _D093, scheme='two_person_practical'),
    sub(1086, 'goals_higher_priority(A,X)', 'incompatible_goal(A,X)', OWN, _D093, scheme='two_person_practical'),
    sub(1087, 'side_effect_other_act(B,A)', 'bad_outweighs(Y,X)', OWN, _D093, scheme='two_person_practical'),
    sub(1089, 'possible_action(Y)', 'possible_bring_about(A,Y)', OWN, _D093, scheme='two_person_practical'),
    sub(1105, 'possible(X)', 'possible_goal(X)', OWN, _D093, scheme='waste'),
    insert(1031, '    exceptions:', OWN, _D023, scheme='practical_goal'),
    insert(1031, '      - realize_more_effectively(P,G,X)', OWN, _D023, scheme='practical_goal'),
    insert(1031, '      - incompatible_goal(P,G)', OWN, _D023, scheme='practical_goal'),
    insert(1031, '      - bad_outweighs(X,G)', OWN, _D023, scheme='practical_goal'),
    insert(1105, '    exceptions:', OWN, _D033, scheme='waste'),
    insert(1105, '      - reassessment_against_continuing(A,X)', OWN, _D033, scheme='waste'),
    insert(1044, '    exceptions:', OWN, _D023, scheme='end_and_means_1'),
    insert(1044, '      - means_bad_outweighs(X,Y)', OWN, _D023, scheme='end_and_means_1'),
]
PRACTICAL_C4 += [insert(1045, text, ADD, _D022G, scheme='end_and_means_bad') for text in [
    '  - id: end_and_means_bad',
    '    meta:',
    '      title: Ends and Means - a Bad End Condemns Its Means',
    '      source: >',
    '        Walton, Douglas and Reed, Chris and Macagno, Fabrizio (2008). Argumentation Schemes. Cambridge',
    '        University Press, ch. 9, entry 22.6.1 (its negative reading), p. 325. Chaim Perelman and Lucie',
    '        Olbrechts-Tyteca, The New Rhetoric: A Treatise on Argumentation, Notre Dame, Ind.: University of',
    '        Notre Dame Press, 1969, pp. 273-278. As the schemes library has it (decision D022), with the',
    '        question of the opposite value that end and means 1 borrows (D093).',
    '    variables: [X,Y]',
    '    conclusions:',
    '      - bad(X)',
    '    premises:',
    '      - means_to_end(X,Y)',
    '      - bad(Y)',
    '    exceptions:',
    '      - means_good_outweighs(X,Y)',
    '',
]]
PRACTICAL_C4 += [insert(1045, text, ADD, _D022, scheme='end_and_means_less_bad') for text in [
    '  - id: end_and_means_less_bad',
    '    meta:',
    '      title: Ends and Means - a Good End Makes a Bad Means Less Bad',
    '      source: >',
    '        Walton, Douglas and Reed, Chris and Macagno, Fabrizio (2008). Argumentation Schemes. Cambridge',
    '        University Press, ch. 9, entry 22.6.1 (its graded reading), p. 325. Chaim Perelman and Lucie',
    '        Olbrechts-Tyteca, The New Rhetoric: A Treatise on Argumentation, Notre Dame, Ind.: University of',
    '        Notre Dame Press, 1969, pp. 273-278. As the schemes library has it (decision D022).',
    '    variables: [X,Y]',
    '    conclusions:',
    '      - less_bad_as_means(X,Y)',
    '    premises:',
    '      - means_to_end(X,Y)',
    '      - good(Y)',
    '      - bad(X)',
    '',
]]
PRACTICAL_C4 += [insert(1106, text, ADD, _BR, scheme='bridge_from_agent') for text in [
    '  - id: bridge_from_agent',
    '    meta:',
    '      title: From What an Agent Should Do to the Action (bridge)',
    '      source: >',
    "        WAG's bridge (decision D063, refined 2026-11-22; D093): an explicit warrant, with a premise its",
    '        arguer supports, from a conclusion that names an agent, should_do(P,A), to the recommendation',
    '        should_be_performed(A), when it falls to P to decide whether to go ahead with A. Not in the',
    '        compendium.',
    '    variables: [P,A]',
    '    conclusions:',
    '      - should_be_performed(A)',
    '    premises:',
    '      - should_do(P,A)',
    '      - deliberating_agent(P,A)',
    '',
]]
PRACTICAL_C4 += [insert(1106, text, ADD, _BR, scheme='bridge_from_continuing') for text in [
    '  - id: bridge_from_continuing',
    '    meta:',
    '      title: From Continuing to Try to the Action (bridge)',
    '      source: >',
    "        WAG's bridge (decision D063, refined 2026-11-22: continuing an activity binds to the continuing",
    "        action, not only to its goal; D093): from waste's conclusion, that an agent ought to continue trying",
    '        to realize a goal, to the recommendation of an action that continues the effort, when the decision',
    "        is the agent's, with practical reasoning's questions for the means it chooses. Not in the",
    '        compendium.',
    '    variables: [P,G,A]',
    '    conclusions:',
    '      - should_be_performed(A)',
    '    premises:',
    '      - ought_to_continue(P,G)',
    '      - continues_trying(A,G)',
    '      - deliberating_agent(P,A)',
    '    assumptions:',
    '      - possible_bring_about(P,A)',
    '    exceptions:',
    '      - realize_more_effectively(P,G,A)',
    '      - bad_outweighs(A,G)',
    '',
]]
PRACTICAL_C4 += [insert(2033, text, ADD, _D031, scheme='sunk_costs_precommitment') for text in [
    '  - id: sunk_costs_precommitment',
    '    meta:',
    '      title: Argument from Sunk Costs (the commitment form)',
    '      source: >',
    '        Walton, Douglas and Reed, Chris and Macagno, Fabrizio (2008). Argumentation Schemes. Cambridge',
    "        University Press, pp. 135-136, and ch. 9, entry 25, pp. 326-327. Douglas Walton, 'The Sunk Costs",
    "        Fallacy or Argument from Waste', Argumentation 16 (2002), pp. 488-489. As the schemes library has it",
    '        (decision D031).',
    '    variables: [P,A,T1,T2]',
    '    conclusions:',
    '      - should_do(P,A)',
    '    premises:',
    '      - choice_at(T2,A)',
    '      - precommitted(P,A,T1,T2)',
    '',
]]

# ----------------------------------------------------------------------
# 2026-11-26: the answer scheme for the bridges' exception (decision D095 (3),
# taken by the owner on 2026-11-26; WAG's docs/proposals/D095.md, version 2,
# after an independent review). It concludes worth_finding_out_first(A,G)
# from the conditions of the owner's declaration under D053 (2026-11-25): an
# investigation I that would settle whether A brings about G, done before the
# decision on A must be taken, whose costs and risks are worth bearing.
# Templates are our own.
_D095 = ("D095 (3): WAG's answer scheme for the bridges' exception worth_finding_out_first(A,G), from the "
         "conditions of the owner's declaration under D053 (2026-11-25): the investigation would settle the "
         "question, in time, at a cost and risk worth bearing. Decided by the owner on 2026-11-26 (proposal D095)")
_TD = "template for the answer scheme's premises (D095), in our own words"
FINDING_OUT_D095 = [
    insert(119, '  done_in_time/2: "%s can be done before the decision on action %s must be taken."', ADD, _TD),
    insert(332, '  settles_whether/3: "%s would settle, reliably enough for the decision, whether action %s brings about %s."', ADD, _TD),
    insert(393, '  worth_its_costs/3: "The costs and risks of %s are worth bearing to know whether action %s brings about %s before that possibility counts in the decision."', ADD, _TD),
]
FINDING_OUT_D095 += [insert(1926, text, ADD, _D095, scheme='finding_out_first') for text in [
    '  - id: finding_out_first',
    '    meta:',
    '      title: Argument for Finding Out First',
    '      source: >',
    "        WAG's answer scheme (decision D095 (3), 2026-11-26), on the owner's declaration under D053",
    "        (2026-11-25) of the bridges' exception worth_finding_out_first(A,G): it concludes the exception",
    '        from the conditions the declaration names. Not in the compendium. After Douglas Walton, The New',
    '        Dialectic: Conversational Contexts of Argument, University of Toronto Press, Toronto, 1998, p. 203',
    '        (a shift to information-seeking within a critical discussion), and Douglas Walton, Fundamentals of',
    '        Critical Argumentation, Cambridge University Press, Cambridge, 2006, p. 85 (delaying a decision to',
    '        collect information).',
    '    variables: [A,G,I]',
    '    conclusions:',
    '      - worth_finding_out_first(A,G)',
    '    premises:',
    '      - settles_whether(I,A,G)',
    '      - done_in_time(I,A)',
    '      - worth_its_costs(I,A,G)',
    '',
]]

# ----------------------------------------------------------------------
# 2026-11-27: the causal exception names its effect (D071, decided under the
# owner's standing rule of 2026-11-22; D097, decided by the owner on 2026-11-27),
# and cause to effect cites its source (D040, decided under the standing rule of
# 2026-11-22): proposal D040-D071-D097, version 2, after an independent review.
_D097 = ("D071, D097: the exception named only the cause, so an answer that something blocks one effect of a "
         "cause undercut every causal step from that cause (the engine test of proposal D055-D059's second "
         "review, 2026-11-22; the first gold's G2, 2026-11-27); now interference(E1,E2), as the book's 28/CQ3 "
         "is about the effect in the case at hand. Decided under the owner's standing rule of 2026-11-22 and "
         "by the owner on 2026-11-27 (proposal D040-D071-D097)")
_D097T = "template for the two-place exception (D071, D097), in our own words"
_D040 = ("D040: cause_to_effect cites the book's entry 28 (p. 328) and the reference it prints, as "
         "cause_to_effect_modal cites the reference. Decided under the owner's standing rule of 2026-11-22 "
         "(proposal D040-D071-D097)")
CAUSAL_D097 = [
    dict(op="set", line=197, before='  interference/1: "An event has occurred which interferes with event %s."',
         after='  interference/2: "Another causal factor in this case keeps, or would keep, %s from bringing about %s."',
         category=OWN, reason=_D097T),
    sub(1748, "interference(E1)", "interference(E1,E2)", OWN, _D097, scheme="cause_to_effect"),
    sub(1749, "interference(E1)", "interference(E1,E2)", OWN, _D097, scheme="cause_to_effect_modal"),
]
CAUSAL_D097 += [insert(1740, text, OWN, _D040, scheme="cause_to_effect") for text in [
    '      source: >',
    '              Walton, Douglas and Reed, Chris and Macagno, Fabrizio (2008). Argumentation Schemes.',
    '              Cambridge University Press, p. 328 (scheme 28), citing Douglas Walton, A Pragmatic Theory of',
    '              Fallacy. Tuscaloosa and London: University of Alabama Press, 1995, pp. 140-141.',
]]

# ----------------------------------------------------------------------
# 2026-12-04: argument from example generalizes from its case (D014), and falsification concludes against the
# hypothesis (D054), both decided under the owner's standing rule of 2026-11-22: proposal D014-D054, after its
# check and an independent review.
_D014 = ("D014: from_example reasons from a particular case to a rule, as the book's entry 6.1 (p. 314) and its cited "
         "source (Walton 1995, p. 135) print it: the case has_properties(A,P1,P2) is the premise and the rule "
         "usually_properties(P1,P2), without the individual, the conclusion, where walton.yml had them the other way "
         "round. Decided under the owner's standing rule of 2026-11-22 (proposal D014-D054)")
_D014S = ("D014: from_example cites the book's entry 6.1 (p. 314) and the reference it prints for it, where it cited "
          "the reference the book prints for 6.2-6.4 (proposal D014-D054)")
_D014T = "template for the rule over any individual (D014), in our own words; both_properties/3 goes with its only use"
_D054 = ("D054: falsification concludes the negation of the hypothesis, as the book's entry 32.2 (pp. 331-332) "
         "concludes, where it concluded the negated event its own premise reports; its assumption reads "
         "sufficient_correlation(H,A), as verification's does. Decided under the owner's standing rule of "
         "2026-11-22 (proposal D014-D054)")
EXAMPLE_FALSIFICATION_D014_D054 = [
    delete(58, '  both_properties/3: "Therefore, generally, if %s has property %s then it also has property %s."', OWN, _D014T),
    insert(381, '  usually_properties/2: "Usually, whatever has property %s also has property %s."', OWN, _D014T),
    dict(op="set", line=588,
         before="              Ch. Perelman and L. Olbrechts-Tyteca, The New Rhetoric: A Treatise on Argumentation.",
         after=("              Walton, Douglas and Reed, Chris and Macagno, Fabrizio (2008). Argumentation Schemes.\n"
                "              Cambridge University Press, p. 314 (scheme 6.1), citing Douglas Walton, A Pragmatic Theory of"),
         category=OWN, reason=_D014S, scheme="from_example"),
    dict(op="set", line=589,
         before="              Notre Dame, Ind.: University of Notre Dame Press, 1969, pp. 357-368.",
         after="              Fallacy. Tuscaloosa and London: University of Alabama Press, 1995, p. 135.",
         category=OWN, reason=_D014S, scheme="from_example"),
    sub(592, "has_properties(A,P1,P2)", "usually_properties(P1,P2)", OWN, _D014, scheme="from_example"),
    sub(594, "both_properties(A,P1,P2)", "has_properties(A,P1,P2)", OWN, _D014, scheme="from_example"),
    sub(1273, "\u00acA", "\u00acH", OWN, _D054, scheme="evidence_hypothesis_falsification"),
    sub(1278, "sufficient_correlation(A,H)", "sufficient_correlation(H,A)", OWN, _D054, scheme="evidence_hypothesis_falsification"),
]

# ----------------------------------------------------------------------
# 2026-12-06: division runs from the whole to its parts (D042, decided under the owner's standing rule of 2026-11-22),
# and two formulas lose the space before their bracket (D154, decided by the owner on 2026-12-06, which applies both by
# one change, between wave 1 and wave 2, through its proposal and the gate): proposal D042-D154.
_D042 = ("D042: division runs from the whole to its parts, as the book's entry 10.1 (p. 317) and its cited source, Woods "
         "and Walton's Argument: The Logic of the Fallacies (1982, pp. 206-208), give it: the premise has_property(A,P), "
         "that the whole has the property, and the conclusion all_parts_property(A,P), that all its parts have it, "
         "composition's two statements the other way round (p. 208), where walton.yml had composition_generic's formulas. "
         "Decided under the owner's standing rule of 2026-11-22; applied by D154 (proposal D042-D154)")
_D042H = ("D042: division's own assumption, that the property passes from the whole to each of its parts (its divisional "
          "heredity; Woods and Walton 1982, p. 207), which the book's 10.1 CQ1 asks about, where it had composition's "
          "all_parts_has(A,P), which restates composition's premise. Decided under the owner's standing rule of "
          "2026-11-22; applied by D154 (proposal D042-D154)")
_D042T = "template for division's heredity assumption (D042), in our own words"
_D042P = ("D042: has_property(A,P) is division's premise now as well as composition's conclusion, so its template drops "
          "the conclusion's 'Therefore,' (a premise whose template opens 'Therefore' reads as a conclusion; see the "
          "semantic concerns); the statement is unchanged (proposal D042-D154)")
_D154 = ("D154: a space before '(': Carneades' term parser accepts it, but WAG's readers do not (validate.py's parse and "
         "Go's predicateCall, internal/annotate): they read the formula as one atom, which an annotator who copies the "
         "template as written names, an atom no lexicon has (the reviews' P3). Decided by the owner on 2026-12-06 "
         "(proposal D042-D154)")
CATALOGUE_ERRATA_D042_D154 = [
    insert(117, '  divisionally_hereditary/2: "If %s as a whole has property %s, each of its parts has it too."', OWN, _D042T),
    dict(op="set", line=169, before='  has_property/2: "Therefore, %s has property %s."',
         after='  has_property/2: "%s has property %s."', category=OWN, reason=_D042P),
    sub(624, "carry_out_act (A,X)", "carry_out_act(A,X)", SYN, _D154, scheme="from_model"),
    sub(700, "has_property(A,P)", "all_parts_property(A,P)", OWN, _D042, scheme="division_generic"),
    sub(702, "all_parts_property(A,P)", "has_property(A,P)", OWN, _D042, scheme="division_generic"),
    sub(704, "all_parts_has(A,P)", "divisionally_hereditary(A,P)", OWN, _D042H, scheme="division_generic"),
    sub(1187, "data_account (A1,D)", "data_account(A1,D)", SYN, _D154, scheme="abductive_backward"),
]

# ----------------------------------------------------------------------
# 2026-12-09: four title defects, corrected by the same change (D154's, change 4, between wave 1 and wave 2; the
# workspace's CATALOGUE-ERRATA.md, sections 10 and 11). A title reaches the annotator's system prompt and every menu of
# schemes, where a scheme whose title is another's, empty, missing or shared shows its id alone. Two titles are their
# compendium entries' names (links.json): verbal_classification_vagueness's, 16's, and rule_mental_world's, 54.3's
# under 54's, in the form its siblings' titles take. Three add a marker of our own to an entry's name: abduction's,
# entry 31's name with "(Carneades' form)" (revised on 2026-12-10 after the independent review's finding 6: it was
# our own "Generic Abduction"), and the slippery slope's two halves, 49's name with "- Base Case" and "- Inductive
# Step". Typo edits, as the cleaning's title repairs were (opposition-descriptive_3's, line 734): no formula changes.
_D154T = ("; corrected by D154's change (change 4), between wave 1 and wave 2, since a title reaches the annotator's "
          "system prompt and every menu of schemes (the workspace's CATALOGUE-ERRATA.md, sections 10 and 11)")
_ABD = ("title missing: abduction, upstream Carneades' abduction (an observation S, a theory T that explains S and "
        "contains the hypothesis H; a more coherent explanation of S its exception), had no meta block, so a reader saw "
        "its id alone, and it shares its one book link, the compendium's 31.1 (p. 329, partial), with "
        "abductive_backward ('Abductive Argumentation Scheme - Backward Argumentation Scheme'). Its title is the name "
        "of entry 31, the family both belong to, 'Abductive Argumentation Scheme', with a marker of our own, "
        "'(Carneades' form)': the scheme is upstream Carneades' formalization, the example it comes from "
        "(carneades-4/examples/AGs/YAML/abduction.yml, 'Abduction Argumentation Scheme'), where abductive_backward "
        "follows the book's 31.1; its source cites 31.1's page, as that example cites the book" + _D154T)
_SS = ("title shared: slippery_slope_base_case and slippery_slope_inductive_step, the two halves of upstream Carneades' "
       "recursive encoding of the slippery slope argument (the compendium's 49, which cites the same pages of Walton "
       "1992), were both 'Slippery Slope Argument', so a reader could not tell them apart; each keeps that title and "
       "names its half: ")
TITLES_D154 = [
    dict(op="set", line=813, before="      title: Argument From Definition to Verbal Classification ",
         after="      title: Argument From Vagueness of a Verbal Classification", category=TYPO,
         reason="title of definition_to_verbal_classification (the compendium's 15) on the scheme of 16, the argument "
                "from vagueness of a verbal classification, as its source (Walton 1996, pp. 102-103) and its sibling "
                "verbal_classification_arbitrariness (17, 'Argument From Arbitrariness of a Verbal Classification') "
                "name it" + _D154T, scheme="verbal_classification_vagueness"),
    dict(op="set", line=1606, before="      title: ",
         after="      title: Argument For Constitutive Rule Claims - Mental World Premise", category=TYPO,
         reason="title empty: the scheme is the compendium's 54.3, the Mental World Premise of 54, the Argument For "
                "Constitutive-Rule Claims (its source: Grennan 1997, p. 196), named as its siblings "
                "rule_physical_world_1 and rule_physical_world_2 name 54.1 and 54.2" + _D154T,
         scheme="rule_mental_world"),
] + [insert(1703, text, TYPO, _ABD, scheme="abduction") for text in [
    "    meta:",
    "      title: Abductive Argumentation Scheme (Carneades' form)",
    "      source: >",
    "              Walton, Douglas and Reed, Chris and Macagno, Fabrizio (2008).",
    "              Argumentation Schemes. Cambridge University Press, p. 329.",
]] + [
    sub(1995, "Slippery Slope Argument", "Slippery Slope Argument - Base Case", TYPO,
        _SS + "the base case, from an action that would realize an event with horrible costs to not performing it"
        + _D154T, scheme="slippery_slope_base_case"),
    sub(2007, "Slippery Slope Argument", "Slippery Slope Argument - Inductive Step", TYPO,
        _SS + "the inductive step, which carries horrible costs back along a causal link" + _D154T,
        scheme="slippery_slope_inductive_step"),
]

# ----------------------------------------------------------------------
# 2026-12-16: change 5's catalogue (proposal D173): the decided candidates C001, C002, C009, C010 and C004's
# exceptions; answer schemes for interference, too_slight and difference_against (on D095's model); and, pending
# under D047 in change 5's round (one rejected is removed before the merge), the candidates D-04 and D-01, D139's
# pragmatic argument, end_too_slight on end_and_means_1 (C005's question at a good end) and better_alternative on
# positive consequences with its answer scheme (C017's question). Templates are our own, or D139's sketch's.
_D173 = ("change 5, proposal D173 (the Other analysis and its pilot census, 16 December 2026): "
         "a scheme or exception the coders needed, so that a step is coded with it and not with Other")
_D173T = "template for proposal D173's schemes, in our own words"

CHANGE5_D173 = [
    insert(13, '  acceptable_premises/1: "The premises of %s are plainly acceptable."', ADD, _D173T),
    insert(23, '  alike_for/3: "%s and %s are alike in every respect that matters to the criterion %s."', ADD, _D173T),
    insert(26, '  all_properties/2: "Everything that has property %s has property %s."', ADD, _D173T),
    insert(34, '  applied_to/2: "The criterion %s is applied to %s."', ADD, _D173T),
    insert(49, '  bad_outweighs_for/2: "What %s leads to that is bad matters more than %s."', ADD, _D173T),
    insert(49, '  bad_outweighs_prospect/2: "What %s leads to that is bad matters more than the prospect of %s."', ADD, _D173T),
    insert(50, '  bears_against/2: "The difference %s tells against %s."', ADD, _D173T),
    insert(53, '  better_alternative/2: "A course that could be taken in place of %s would bring about %s as fully, at less cost or more easily."', ADD, _D173T),
    insert(57, '  blocks/3: "%s would keep %s from bringing about %s."', ADD, _D173T),
    insert(63, '  brings_about_as_fully/3: "The action %s would bring about %s at least as fully as the action %s."', ADD, _D173T),
    insert(66, '  can_do/2: "%s is in a position to undertake %s."', ADD, _D173T),
    insert(103, '  costs_less/2: "%s costs less, or is easier, than %s."', ADD, _D173T),
    insert(110, '  decides/2: "The criterion %s should decide the case of %s."', ADD, _D173T),
    insert(115, '  differs/3: "%s and %s differ in %s."', ADD, _D173T),
    insert(122, '  end_too_slight/2: "In judging %s, the benefit of serving the end %s is too slight to justify a favourable verdict."', ADD, _D173T),
    insert(134, '  expects/3: "%s expects %s to bring about %s."', ADD, _D173T),
    insert(141, '  forced_choice/3: "%s must take one of the courses %s and %s, and can take either."', ADD, _D173T),
    insert(152, '  good_outweighs_for/2: "What %s leads to that is good matters more than %s."', ADD, _D173T),
    insert(152, '  good_outweighs_prospect/2: "What %s leads to that is good matters more than the prospect of %s."', ADD, _D173T),
    insert(204, '  leads_to/2: "%s leads to %s."', ADD, _D173T),
    insert(205, '  less_bad/2: "%s is less bad than %s."', ADD, _D173T),
    insert(205, '  likely_to_do/2: "%s is likely to undertake %s."', ADD, _D173T),
    insert(207, '  may_lead_to/2: "%s may lead to %s."', ADD, _D173T),
    insert(230, '  negligible_for_decision/2: "Under the criteria for deciding on action %s, the outcome %s, at so small an extent, does not count."', ADD, _D173T),
    insert(230, '  net_benefit/1: "All told, the benefits of the action %s outweigh its costs."', ADD, _D173T),
    insert(230, '  net_cost/1: "All told, the costs of the action %s outweigh its benefits."', ADD, _D173T),
    insert(230, '  no_better_all_told/2: "All told, %s would be no better than %s."', ADD, _D173T),
    insert(290, '  present_factor/2: "%s is present, or would come with %s, in this case."', ADD, _D173T),
    insert(318, '  relevant_disanalogy/2: "%s and %s differ in a respect that bears on whether their premises support their conclusions."', ADD, _D173T),
    insert(328, '  same_form/2: "%s argues from its premises to its conclusion by the same warrant as %s."', ADD, _D173T),
    insert(344, '  slight/2: "What the action %s would bring about of %s is small."', ADD, _D173T),
    insert(355, '  stronger_case/3: "%s is a stronger case than %s for %s."', ADD, _D173T),
    insert(355, '  stronger_counter_incentive/3: "%s has a reason not to undertake %s that outweighs %s."', ADD, _D173T),
    insert(358, '  substitute_for/2: "%s could be taken in place of %s, by the same agent, in this decision."', ADD, _D173T),
    insert(368, '  third_option/3: "%s has a course open other than %s and %s, so that neither need be taken."', ADD, _D173T),
    insert(378, '  unacceptable_conclusion/1: "The conclusion of %s is plainly unacceptable."', ADD, _D173T),
    insert(378, '  undercut/1: "%s does not support its conclusion."', ADD, _D173T),
    insert(389, '  wants/2: "%s wants %s."', ADD, _D173T),
    insert(390, '  weighs_in_judging/2: "In judging %s, the prospect of %s is likely or serious enough to count."', ADD, _D173T),
    insert(402, '  wrongly_spared/2: "%s should not have been spared the criterion %s."', ADD, _D173T),
    insert(1925, '      - better_alternative(A,G)', OWN, _D173, scheme='positive_consequences'),
    insert(1925, '      - net_cost(A)', OWN, _D173, scheme='positive_consequences'),
    insert(1896, '      - net_benefit(A)', OWN, _D173, scheme='negative_consequences'),
    insert(1044, '      - end_too_slight(X,Y)', OWN, _D173, scheme='end_and_means_1'),
]
CHANGE5_D173 += [insert(2068, text, ADD, _D173, scheme='a_fortiori') for text in ['', '  - id: a_fortiori', '    meta:', '      title: Argument a fortiori', '      source: >', "        WAG's scheme from candidate C001 (decision D056, 2026-11-22; applied by change 5, proposal D173). The", "        argument a fortiori, which the book's analogy (7) fits badly (the guidelines' analogy section); it", "        shares analogy's exception difference_against. A reply that denies the ranking, in the respect the", "        argument relies on (which the cases' bindings carry), challenges its premise stronger_case(C2,C1,P2);", '        one that grants the ranking and names another respect that tells against the claim argues the', '        exception. Not in the compendium.', '    variables: [P1,P2,C1,C2]', '    conclusions:', '      - P2', '    premises:', '      - in_case(P1,C1)', '      - stronger_case(C2,C1,P2)', '      - corresponds(P1,P2)', '    exceptions:', '      - difference_against(C1,C2,P2)']]
CHANGE5_D173 += [insert(2068, text, ADD, _D173, scheme='parallel_argument_refutation') for text in ['', '  - id: parallel_argument_refutation', '    meta:', '      title: Refutation by parallel argument', '      source: >', "        WAG's scheme from candidate C002 (decision D056, 2026-11-22; applied by change 5, proposal D173).", '        Refutation by a parallel argument that reasons by the same warrant, with plainly acceptable premises', '        and a plainly unacceptable conclusion (Walton 1995, A Pragmatic Theory of Fallacy, PDF p. 90:', "        refutation by counterexample, after Massey 1975). Its exception, since the review of D173's first", '        version, is a relevant disanalogy in either direction: a difference between the two arguments that', '        bears on whether their premises support their conclusions. Not in the compendium.', '    variables: [A,B]', '    conclusions:', '      - undercut(A)', '    premises:', '      - same_form(B,A)', '      - acceptable_premises(B)', '      - unacceptable_conclusion(B)', '    exceptions:', '      - relevant_disanalogy(A,B)']]
CHANGE5_D173 += [insert(2068, text, ADD, _D173, scheme='incentive_prediction') for text in ['', '  - id: incentive_prediction', '    meta:', "      title: Prediction from an agent's incentives", '      source: >', "        WAG's scheme from candidate C009 (decision D068, 2026-11-22; applied by change 5, proposal D173). A", '        prediction of what an agent will do from what the agent expects an action to bring and wants; its', '        exception is a reason not to do the action that outweighs the incentive cited. Not in the compendium,', "        the book's pp. 1-138 or ND (the registry's search of 2026-10-23).", '    variables: [P,A,G]', '    conclusions:', '      - likely_to_do(P,A)', '    premises:', '      - can_do(P,A)', '      - expects(P,A,G)', '      - wants(P,G)', '    exceptions:', '      - stronger_counter_incentive(P,A,G)']]
CHANGE5_D173 += [insert(2068, text, ADD, _D173, scheme='lesser_evil') for text in ['', '  - id: lesser_evil', '    meta:', '      title: The lesser evil', '      source: >', "        WAG's scheme from candidate C010 (decision D083, 2026-12-13; applied by change 5, proposal D173). A", '        supported forced choice between feasible courses for one decision maker (D083): P must take one of A', "        and B and can take either, both bring about something bad, and A's is the less bad, so A should be", "        taken. Its exceptions are a third course open to P, so that neither need be taken (the sketch's weak", '        point), and a balance that the compared harms leave out, by which A would be no better than B all told', "        (as C004's balance is an exception, D083). It concludes that A should be taken: a rebuttal of an", "        argument against A, while against an argument for B it backs the step to B's not being taken (the", "        guidelines' OC6). An omission keeps D069's coding unless the claim asserts the forced choice (D083).", '        Not in the compendium.', '    variables: [P,A,B,G1,G2]', '    conclusions:', '      - should_be_performed(A)', '    premises:', '      - forced_choice(P,A,B)', '      - brings_about(A,G1)', '      - brings_about(B,G2)', '      - bad(G1)', '      - bad(G2)', '      - less_bad(G1,G2)', '    exceptions:', '      - third_option(P,A,B)', '      - no_better_all_told(A,B)']]
CHANGE5_D173 += [insert(2068, text, ADD, _D173, scheme='factor_interference') for text in ['', '  - id: factor_interference', '    meta:', '      title: Argument from an Interfering Factor', '      source: >', "        WAG's answer scheme for cause to effect's exception interference(E1,E2) (proposal D173, change 5), on", "        D095's model: it concludes the exception from a factor present in the case and its blocking the", "        effect, the book's 28/CQ3 made out (D071, D097). Not in the compendium.", '    variables: [E1,E2,F]', '    conclusions:', '      - interference(E1,E2)', '    premises:', '      - present_factor(F,E1)', '      - blocks(F,E1,E2)']]
CHANGE5_D173 += [insert(2068, text, ADD, _D173, scheme='slight_consequence') for text in ['', '  - id: slight_consequence', '    meta:', '      title: Argument from a Slight Consequence', '      source: >', "        WAG's answer scheme for the consequence schemes' exception too_slight(A,G) (proposal D173, change 5),", "        on D095's model: candidate C005's question (how serious is the cited consequence?; decision D065,", '        2026-11-22) made out. D065 sets no threshold of reach (one grave consequence can decide), so the', '        scheme has two premises: what A would bring about of G is small, and, under the criteria for deciding', '        on A, the outcome at so small an extent does not count. Not in the compendium.', '    variables: [A,G]', '    conclusions:', '      - too_slight(A,G)', '    premises:', '      - slight(A,G)', '      - negligible_for_decision(A,G)']]
CHANGE5_D173 += [insert(2068, text, ADD, _D173, scheme='relevant_difference') for text in ['', '  - id: relevant_difference', '    meta:', '      title: Argument from a Relevant Difference', '      source: >', "        WAG's answer scheme for analogy's exception difference_against(C1,C2,P2) (proposal D173, change 5), on", "        D095's model: the book's 7/CQ1 (a difference between the cases that tells against the claim) made out.", '        Not in the compendium.', '    variables: [C1,C2,P2,D]', '    conclusions:', '      - difference_against(C1,C2,P2)', '    premises:', '      - differs(C1,C2,D)', '      - bears_against(D,P2)']]
CHANGE5_D173 += [insert(2068, text, ADD, _D173, scheme='better_course') for text in ['', '  - id: better_course', '    meta:', '      title: Argument from a Better Course', '      source: >', "        WAG's answer scheme for the exception better_alternative(A,G) that proposal D173 (change 5) adds to", "        positive consequences, candidate C017's question: another course, which could be taken in A's place in", '        the same decision, would bring about the same good at least as fully, at less cost or more easily.', '        D066 (2026-11-22) coded such a course, said to be better, as Other naming C017 against a consequence', "        argument; this amends it, to be decided under D047 in change 5's round. A reply that only proposes", '        another course, or amends A, keeps its route under D066. Not in the compendium.', '    variables: [A,B,G]', '    conclusions:', '      - better_alternative(A,G)', '    premises:', '      - substitute_for(B,A)', '      - brings_about_as_fully(B,G,A)', '      - costs_less(B,A)']]
CHANGE5_D173 += [insert(2068, text, ADD, _D173, scheme='treat_alike') for text in ['', '  - id: treat_alike', '    meta:', '      title: Argument from Treating Like Cases Alike', '      source: >', "        WAG's scheme from draft D-04 (the Other analysis, 16 December 2026: three verified sightings in three", "        discussions; to be decided under D047 in change 5's round). Perelman and Olbrechts-Tyteca's argument", '        from the rule of justice, that beings in the same category should be treated alike (as Walton and', '        Macagno 2015, A classification system for argumentation schemes, PDF p. 4, reports it). It concludes', "        that the criterion should not decide this case; its exception is the draft's second question, that the", '        other case was the mistake. Not in the compendium.', '    variables: [R,C1,C2]', '    conclusions:', '      - ¬decides(R,C1)', '    premises:', '      - applied_to(R,C1)', '      - ¬applied_to(R,C2)', '      - alike_for(C1,C2,R)', '    exceptions:', '      - wrongly_spared(C2,R)']]
CHANGE5_D173 += [insert(2068, text, ADD, _D173, scheme='counterexample') for text in ['', '  - id: counterexample', '    meta:', '      title: Argument from a Counterexample', '      source: >', "        WAG's scheme from draft D-01 (the Other analysis, 16 December 2026; to be decided under D047 in change", "        5's round). A general claim, that whatever has the first property has the second, denied by a case", '        that has the first and lacks the second; in mathematics the move Lakatos describes (Aberdein 2020,', '        arXiv 2011.13845, p. 5). It answers a universal claim: a claim meant to hold only for the most part is', "        not refuted by one case, which the attack's target settles (the guidelines' R22), not an exception.", '        Not in the compendium.', '    variables: [A,P1,P2]', '    conclusions:', '      - ¬all_properties(P1,P2)', '    premises:', '      - has_property(A,P1)', '      - ¬has_property(A,P2)']]
CHANGE5_D173 += [insert(2068, text, ADD, _D173, scheme='pragmatic_evaluation_good') for text in ['', '  - id: pragmatic_evaluation_good', '    meta:', '      title: The Pragmatic Argument (positive, evaluative)', '      source: >', '        The pragmatic argument in its evaluative form, which judges a thing or an event by what it leads to', '        (Chaim Perelman and Lucie Olbrechts-Tyteca, The New Rhetoric, 1969, p. 266, as Douglas Walton, The', "        Place of Emotion in Argument, 1992, p. 167, quotes it). D139's sketch (decision D139, version 2c,", '        2026-12-14), applied by change 5 (proposal D173) for an effect the thing is said to lead to, and to be', "        decided under D047 in change 5's round. For things and events: a verdict on an act is a consequence", '        argument (OC1). Not in the compendium.', '    variables: [X,G]', '    conclusions:', '      - good(X)', '    premises:', '      - leads_to(X,G)', '      - good(G)', '    exceptions:', '      - bad_outweighs_for(X,G)']]
CHANGE5_D173 += [insert(2068, text, ADD, _D173, scheme='pragmatic_evaluation_bad') for text in ['', '  - id: pragmatic_evaluation_bad', '    meta:', '      title: The Pragmatic Argument (negative, evaluative)', '      source: >', '        The pragmatic argument in its evaluative form, its negative reading (as pragmatic_evaluation_good;', "        D139's sketch, applied by change 5, proposal D173). Not in the compendium.", '    variables: [X,G]', '    conclusions:', '      - bad(X)', '    premises:', '      - leads_to(X,G)', '      - bad(G)', '    exceptions:', '      - good_outweighs_for(X,G)']]
CHANGE5_D173 += [insert(2068, text, ADD, _D173, scheme='pragmatic_evaluation_good_modal') for text in ['', '  - id: pragmatic_evaluation_good_modal', '    meta:', '      title: The Pragmatic Argument from a Possible Effect (positive, evaluative)', '      source: >', '        The pragmatic argument in its evaluative form (as pragmatic_evaluation_good), from an effect the thing', '        or event may lead to. D139 left the mood of the link to its application; WAG keeps the mood of a', '        consequence (D008), so a possible effect has a scheme of its own, whose premise', '        weighs_in_judging(X,G), that the prospect is likely or serious enough to count in judging X, is its', "        arguer's to support. D008's modal consequence schemes reach a practical conclusion through a bridge,", '        since a decision can wait until the possibility is found out; an evaluation decides nothing, so the', '        condition is a premise here. Its exception weighs what X leads to against the prospect of G, not', '        against G, since a good can outweigh a remote prospect and not the effect itself; that the prospect', '        does not count at all is a challenge to weighs_in_judging. Proposal D173 (change 5), after the reviews', "        of its first and second versions; to be decided under D047 in change 5's round. Not in the compendium.", '    variables: [X,G]', '    conclusions:', '      - good(X)', '    premises:', '      - may_lead_to(X,G)', '      - good(G)', '      - weighs_in_judging(X,G)', '    exceptions:', '      - bad_outweighs_prospect(X,G)']]
CHANGE5_D173 += [insert(2068, text, ADD, _D173, scheme='pragmatic_evaluation_bad_modal') for text in ['', '  - id: pragmatic_evaluation_bad_modal', '    meta:', '      title: The Pragmatic Argument from a Possible Effect (negative, evaluative)', '      source: >', '        The pragmatic argument in its evaluative form, from an effect the thing or event may lead to, its', '        negative reading (as pragmatic_evaluation_good_modal), whose exception weighs what X leads to that is', '        good against the prospect of G. Not in the compendium.', '    variables: [X,G]', '    conclusions:', '      - bad(X)', '    premises:', '      - may_lead_to(X,G)', '      - bad(G)', '      - weighs_in_judging(X,G)', '    exceptions:', '      - good_outweighs_prospect(X,G)']]

# ----------------------------------------------------------------------
# 2026-12-24: the rule family (F20), proposal D019-D020-D024-D026, version 6 (change 6 (a), item A1), applied on
# change 6 (a)'s branch and merged only if change 6's gate keeps it: decisions D019, D020, D024, D025 and D026
# (the owner's standing rule of 2026-11-22) and D104-D108 (registered under it on 2026-11-28), with the proposal's
# recommended texts of its choices (C1)-(C7) pending the owner's answers to (C1), (C4) and (C6). Defeasible modus
# ponens takes the defeasible rule premise and an exception for the case at hand; the established rule its two
# exceptions and an actor and action form; argument from rules splits into an evaluative and a prescriptive form,
# and rule is retired (its lines deleted, the first upstream scheme a decision removes); the regulative rule names its
# addressee and scopes its excuse; the exceptional case names its rule and its case, its duplicated assumption
# replaced by the target of 56 CQ2 (point (g)); a bridge carries an exceptional case to the established rule's third
# exception; the precedent slope's conclusion names the rule. Templates are our own, or the schemes library's where
# the decisions adopt its wording. Drafted op for op in edits_c6_rules_draft.py (removed at the application).

_F20 = ("the rule family (F20), proposal D019-D020-D024-D026, version 6, change 6 (a): decisions D019, D020, D024, "
        "D025 and D026 (the owner's standing rule of 2026-11-22) and D104-D108 (registered under it on 2026-11-28)")
_D019 = _F20 + "; D019: defeasible modus ponens gets an exception for the case at hand, which names the rule's two ends"
_D020 = _F20 + "; D020: its rule premise is defeasibly_implies(A,B), which walton.yml had unused, not the strict implies(A,B)"
_D024 = (_F20 + "; D024: the established rule's exceptions, a conflicting or overriding rule (55.1 CQ2) and an exceptional "
         "case or excuse (55.1 CQ3), each scoped to the rule R and the conclusion C, as the schemes library has them")
_D025 = (_F20 + "; D025: the established rule's actor and action form, beside the generic form, as the schemes library's "
         "established_rule_actor; it concludes must_do(P,A), the regulative rule's predicate")
_D026 = (_F20 + "; D026: argument from rules (55.2) bound an evaluation E and a conduct C in its rule premise and its "
         "conclusion, the book's slash; it becomes an evaluative and a prescriptive form, and rule is retired (choice (C2))")
_D104 = (_F20 + "; D104: the exceptional case names its rule R and its case X (choice (C1): every formula names R, and "
         "every one but the general major premise names X); exception_backed(R,X), 56/CQ2 presumed, replaces the "
         "duplicate case_exception(A)")
_D105 = (_F20 + "; D105: the regulative rule names its addressee, addressee_of(A,X), and scopes its excuse to the agent "
         "and the act, excuse_or_overriding_duty(A,X), as the schemes library has them; the 0-ary excuse goes")
_D108 = (_F20 + "; D108: from the exceptional case to the established rule's exception, a bridge with three premises "
         "(choice (C5)): rule_waived(R,X), waiver_takes_effect(R,X) and case_of(C,X)")
_PA = (_F20 + "; point (a), registered under D104: the precedent slope's conclusion names the rule, so that it still "
       "meets the exceptional case's premise case_exception(R,X) for the same rule and case")
_PE = _F20 + "; point (e): the exceptional case's source is Walton 1995, p. 147, where the scheme is; p. 148 holds the argument from precedent"
_PB = (_F20 + "; point (b): a template corrected, our own words or the schemes library's (applicable/1 of a rule, not of "
       "an argument; the book's slash printed as 'prohibited -obligatory-' in the obligation form)")
_PF = _F20 + "; point (f), D105: excuse/0 goes with the 0-ary excuse; it is used by no scheme"
_T = "template for proposal D019-D020-D024-D026's schemes, in our own words"
_TL = "template for proposal D019-D020-D024-D026's schemes, the schemes library's (D024, D025, D105)"
_TC4 = ("template for proposal D019-D020-D024-D026's schemes, in our own words (choice (C4): the schemes library's "
        "repeats eight words of 55.3's rebuttal factor, D043)")
# Two templates reworded on 2026-12-25, after the D047 review of change 6 (a), round 1 (the workspace's
# verify/change6-2026-12-23/d047/read/VERIFY-REVIEW.md), as the owner's choices 2 and 3 have them (the owner took the
# developer's recommendations): the actor form's warrant as the book's conditional (RULES #2), and the exceptional
# case's major premise over any case (RULES #3).
_TR2 = ("template for proposal D019-D020-D024-D026's schemes, in our own words, reworded after the D047 review of change "
        "6 (a), round 1 (2026-12-25), as choice ")
_RULE25 = ("the owner's rule of 2026-12-25 (choices of wording and form are the developer's, decided from the literature, WAG's goals, tests and logic, and a rewording must read more plainly)")
_R3APP = ("; reworded after the D047 review of change 6 (a), round 3 (VERIFY-REVIEW3.md) (RULES #1), settled by the developer under " + _RULE25 + ": applicable(R) names the rule alone, and every application of R on a board shares it, so it says that R governs the matter it is applied to; that R reaches the case at hand is has_conclusion(R,C)'s (OC19)")
_TW = (_TR2 + "2 has it (RULES #2), settled by the developer under " + _RULE25 + ": the warrant is the book's "
       "conditional, 55.1's major premise, in its own words and CQ1's (Walton, Reed and Macagno 2008, p. 343: types of "
       "actions that include A, which x must carry out unless the case is an exception), where the schemes library's "
       "words asserted the duty the argument concludes (D025)")
_TX = (_TR2 + "3 has it (RULES #3), settled by the developer under " + _RULE25 + ": any case, as 56's major premise "
       "is general over its case (Walton, Reed and Macagno 2008, p. 344: if the case of x is an exception, the rule can "
       "be waived in the case of x), choice (C1)'s decided wording")

RULES_F20 = [
    # ---- the templates: eighteen added, in alphabetical order, three changed, one removed --------------------------
    insert(18, '  action_rule_excuse/4: "Case %s supplies an exception, extenuating circumstance or excuse under rule %s for actor %s\'s noncompliance with action %s."', ADD, _TL),
    insert(19, '  addressee_of/2: "%s is subject to the rule concerning %s."', ADD, _TL),
    sub(34, '"Argument %s is applicable."', '"Rule %s governs the matter it is applied to."', OWN, _PB + _R3APP),
    insert(76, '  case_exception/2: "%[2]s is an exception to %[1]s."', ADD, _T),
    insert(77, '  case_of/2: "%s is a conclusion about the case %s."', ADD, _T),
    insert(97, '  conflicting_action_rule/4: "In case %s, an established rule conflicts with or overrides rule %s for actor %s and action %s."', ADD, _TL),
    insert(97, '  conflicting_or_overriding_rule/2: "Another established rule conflicts with or overrides rule %s in its application to conclusion %s."', ADD, _TL),
    sub(118, '"One must not do what is prohibited -obligatory-."',
        '"What is obligatory must be done, and what is prohibited must not be done."', OWN, _PB),
    insert(123, '  established_action_rule/4: "In case %s, rule %s is established for actor %s and requires action %s as an instance of its action types."', ADD, _TL),
    insert(123, '  established_action_warrant/4: "In case %s, if rule %s is established for actor %s and requires types of actions that include %s, then the actor must carry it out unless the case is an exception."', ADD, _TW),
    insert(124, '  evaluation_justified/1: "The evaluation %s is justified."', ADD, _T),
    insert(130, '  exception_backed/2: "Unless %[2]s is a recognized kind of exception to %[1]s, there is evidence that the rule does not reach that case."', ADD, _T),
    insert(131, '  excuse_or_overriding_duty/2: "%s has a good excuse, or a weightier duty, that sets aside the rule on %s."', ADD, _TC4),
    delete(132, '  excuse/0: "The agent has an adequate excuse or an overriding duty."', OWN, _PF),
    sub(248, '"%s is prohibited -obligatory-."', '"%s is obligatory."', OWN, _PB),
    insert(323, '  rule_conduct/2: "When %s is the case, the conduct %s is required."', ADD, _T),
    insert(323, '  rule_evaluation/2: "When %s is the case, the evaluation %s is justified."', ADD, _T),
    insert(323, '  rule_excepted/2: "The defeasible rule from %s to %s has an exception in this case."', ADD, _T),
    insert(323, '  rule_exception_or_excuse/2: "An exceptional case or an adequate excuse defeats rule %s in its application to conclusion %s."', ADD, _TL),
    insert(326, '  rule_waived/2: "%s can be waived for %s."', ADD, _T),
    insert(388, '  waivable_for_exceptions/1: "%s can be waived for any case that is an exception to it."', ADD, _TX),
    insert(388, '  waiver_takes_effect/2: "The waiver of %s for %s takes effect, since the rule\'s own terms except the case or the waiver has been granted."', ADD, _T),

    # ---- precedent_slippery_slope (inserted after line 1573 by ADDITIONS): point (a) ---------------------------------
    sub(1573, "¬case_exception(C0)", "¬case_exception(R,C0)", OWN, _PA, scheme="precedent_slippery_slope"),

    # ---- rule (lines 1618-1629): retired (D026, choice (C2)); line 1630, the blank line after it, stays ---------------
] + [delete(n, before, OWN, _D026, scheme="rule") for n, before in [
    (1618, "  - id: rule"),
    (1619, "    meta:"),
    (1620, "      title: Argument From Rules - From Rules"),
    (1621, "      source: >"),
    (1622, '             Peter Jan Schellens and Menno De Jong, "Argumentation Schemes in Persuasive  Brochures.'),
    (1623, '             "Argumentation 18, 2004, p. 311.'),
    (1624, "    variables: [E,A,C] "),
    (1625, "    conclusions:"),
    (1626, "      - evaluation_justified(E,C)"),
    (1627, "    premises:"),
    (1628, "      - evaluation(A,E,C)"),
    (1629, "      - case(A)"),
]] + [insert(1617, text, ADD, _D026, scheme="rule_evaluative") for text in [
    "  - id: rule_evaluative",
    "    meta:",
    "      title: Argument From Rules - Evaluative Form",
    "      source: >",
    "        Walton, Douglas and Reed, Chris and Macagno, Fabrizio (2008). Argumentation Schemes. Cambridge University",
    "        Press, ch. 9, entry 55.2 (its evaluative reading), p. 343. Peter Jan Schellens and Menno De Jong,",
    '        "Argumentation Schemes in Persuasive Brochures." Argumentation 18, 2004, p. 311. Decision D026.',
    "    variables: [A,E]",
    "    conclusions:",
    "      - evaluation_justified(E)",
    "    premises:",
    "      - rule_evaluation(A,E)",
    "      - case(A)",
    "",
]] + [insert(1617, text, ADD, _D026, scheme="rule_prescriptive") for text in [
    "  - id: rule_prescriptive",
    "    meta:",
    "      title: Argument From Rules - Prescriptive Form",
    "      source: >",
    "        Walton, Douglas and Reed, Chris and Macagno, Fabrizio (2008). Argumentation Schemes. Cambridge University",
    "        Press, ch. 9, entry 55.2 (its prescriptive reading), p. 343. Peter Jan Schellens and Menno De Jong,",
    '        "Argumentation Schemes in Persuasive Brochures." Argumentation 18, 2004, p. 311. Decision D026.',
    "    variables: [A,C]",
    "    conclusions:",
    "      - is_required(C)",
    "    premises:",
    "      - rule_conduct(A,C)",
    "      - case(A)",
]] + [
    # ---- regulative_rule (lines 1631-1643): D105 ---------------------------------------------------------------------
    insert(1641, "      - addressee_of(A,X)", OWN, _D105, scheme="regulative_rule"),
    sub(1643, "- excuse", "- excuse_or_overriding_duty(A,X)", OWN, _D105, scheme="regulative_rule"),

    # ---- exceptional (lines 1645-1658): D104, point (e) --------------------------------------------------------------
    sub(1650, "p. 148", "p. 147", OWN, _PE, scheme="exceptional"),
    sub(1651, "[A,X]", "[R,X]", OWN, _D104, scheme="exceptional"),
    sub(1653, "rule_waived(A)", "rule_waived(R,X)", OWN, _D104, scheme="exceptional"),
    sub(1655, "rule_can_waived(X)", "waivable_for_exceptions(R)", OWN, _D104, scheme="exceptional"),
    sub(1656, "case_exception(A)", "case_exception(R,X)", OWN, _D104, scheme="exceptional"),
    sub(1658, "case_exception(A)", "exception_backed(R,X)", OWN, _D104, scheme="exceptional"),
] + [insert(1659, text, ADD, _D108, scheme="bridge_from_exceptional_case") for text in [
    "  - id: bridge_from_exceptional_case",
    "    meta:",
    "      title: From an Exceptional Case to the Established Rule's Exception (bridge)",
    "      source: >",
    "        WAG's bridge (decisions D108 and D024): when an established rule R can be waived for a case X (the argument",
    "        for an exceptional case, compendium entry 56, p. 344), the waiver takes effect (the rule's own terms except",
    "        the case, or the waiver has been granted) and C is the conclusion about X, an exceptional case defeats R in",
    "        its application to C, the exception rule_exception_or_excuse(R,C) that the argument from an established",
    "        rule takes for its third question (55.1, p. 343). Walton (A Pragmatic Theory of Fallacy, 1995, p. 147)",
    "        presents the exceptional case as the critic's reply to that question, and so does the book itself (pp.",
    "        71-72), where the scheme for it follows the established rule's third question. Not in the compendium.",
    "    variables: [R,X,C]",
    "    conclusions:",
    "      - rule_exception_or_excuse(R,C)",
    "    premises:",
    "      - rule_waived(R,X)",
    "      - waiver_takes_effect(R,X)",
    "      - case_of(C,X)",
    "",
]] + [
    # ---- defeasible_modus_ponens (lines 1798-1805): D020, D019 -------------------------------------------------------
    sub(1803, "implies(A,B)", "defeasibly_implies(A,B)", OWN, _D020, scheme="defeasible_modus_ponens"),
    insert(1805, "    exceptions:", OWN, _D019, scheme="defeasible_modus_ponens"),
    insert(1805, "      - rule_excepted(A,B)", OWN, _D019, scheme="defeasible_modus_ponens"),

    # ---- established_rule (lines 1807-1819): D024 --------------------------------------------------------------------
    insert(1819, "    exceptions:", OWN, _D024, scheme="established_rule"),
    insert(1819, "      - conflicting_or_overriding_rule(R,C)", OWN, _D024, scheme="established_rule"),
    insert(1819, "      - rule_exception_or_excuse(R,C)", OWN, _D024, scheme="established_rule"),
] + [insert(1820, text, ADD, _D025, scheme="established_rule_actor") for text in [
    "  - id: established_rule_actor",
    "    meta:",
    "      title: Argument from an Established Rule - Actor and Action Form",
    "      source: >",
    "        Walton, Douglas and Reed, Chris and Macagno, Fabrizio (2008). Argumentation Schemes. Cambridge University",
    "        Press, ch. 9, entry 55.1, p. 343. As the schemes library has it (decision D025): the case, the rule, the",
    "        agent and the action type the entry names.",
    "    variables: [C,R,P,A]",
    "    conclusions:",
    "      - must_do(P,A)",
    "    premises:",
    "      - established_action_rule(C,R,P,A)",
    "      - established_action_warrant(C,R,P,A)",
    "    exceptions:",
    "      - conflicting_action_rule(C,R,P,A)",
    "      - action_rule_excuse(C,R,P,A)",
    "",
]]

# ----------------------------------------------------------------------
# 2026-12-24: change 6's catalogue, part (a), proposal D186: the decided fixes the register's audit of 2026-12-21
# listed (D002, D010 to D013, D015 to D018, D032, D034 to D038, D058), D083's C008 and C013, each a domain version, and
# two arity faults the developer settled from the literature (X1, X2: D166's practice, 2026-12-24). The open forms
# (F4, F7, F10, F13, F14) follow the developer's notes from the literature (the workspace's
# verify/change6-2026-12-23/decisions). Templates are our own, or the candidates' sketches' (C008, C013). A template
# whose only use goes is kept and listed among the orphans, as the cleaning does; cannot_present_sametime/3, which the
# cleaning itself added for the formula X1 renames, goes.
_D186 = "change 6, proposal D186: "
_D186T = "template for proposal D186 (change 6), in our own words"
_D002 = (_D186 + "D002 (2026-11-22, the owner's standing rule): sign's exception names the finding and the "
         "proposition it would indicate, more_reliable(A,B), as the schemes library has it, so that another explanation "
         "shown against one sign argument does not defeat another; the 0-ary atom was one statement for every sign "
         "argument (audit REPORT §3.2). The alternative event is the answer's witness. The template, keyed /0, becomes "
         "/2, as D097 replaced interference/1")
_D010 = (_D186 + "D010: position_to_know gets an exception for a source who is sincere but not reliable on the claim, "
         "scoped to the claim's domain, beside dishonest(W): the book's question 1/CQ2 asks whether the source is "
         "honest and reliable")
_D012 = (_D186 + "D012, D013: one general-acceptance premise stays, generally_accepted(A), named so that it reads as "
         "accepted, not as true; it is a premise, as the compendium prints it (4), not an assumption. The duplicate "
         "premise generally_true(A) and the assumption go; generally_true/1 is kept as an orphan")
_D012T = (_D186 + "D012: the premise that stays takes the reading of the one that goes, \"is generally accepted as "
          "true\" (its old template lacked the verb)")
_D011 = (_D186 + "D011 (refined 2026-11-22): popular_opinion keeps reason_in_favor(A), as the book concludes; where a "
         "game needs it to meet A, this bridge connects them, an explicit warrant with an exception of its own "
         "(D075's rule for bridges), never counted as evidence beside the reason it bridges (the developer's note F4, "
         "after Walton 1999, pp. 166-167, 224, 236, and 2006, pp. 91-92)")
_D015 = (_D186 + "D015: alternative_cognitive gets an exception for an alternative not considered, the critic's to "
         "show (the book prints no questions for 13)")
_D017 = (_D186 + "D017, D016: exclusiveness is stated in the premise, exclusive_requirement_alternatives(A,B), as the "
         "book's either-or premise reads and the schemes library has it, the proponent's to show; the conclusion is "
         "the negation of is_required(B), which meets only is_required(B): not required is not should not be done "
         "(D016). can_be_required/2 and not_required/1 are kept as orphans")
_D018 = (_D186 + "D018: the target of correlation's second question (29/CQ2, any reason to think the correlation is "
         "more than a coincidence) is widened from explanatory_theory(E1,E2), a theory of how E1 causes E2, which is "
         "one such reason, to more_than_coincidence(E1,E2), a predicate of its own, an assumption still (the "
         "developer's note F7, after Walton, Reed and Macagno 2008, p. 329, and Walton 1995, p. 142); links.json "
         "records the migration. explanatory_theory/2 is kept as an orphan")
_D032 = (_D186 + "D032: verbal_classification gets an exception for a doubtful classification, "
         "doubtful_classification(F,G), which the book's 14/CQ2 asks about (a classification resting on a "
         "definition open to doubt)")
_D034 = (_D186 + "D034: in_domain(S,D) in witness_testimony too, the order position_to_know and every other scheme "
         "use, so that one game question asks about both")
_D035 = (_D186 + "D035: the testimony is a variable of its own, T: the witness gave T as testimony (testifies(W,T)), "
         "and in T the witness states S as true (account_contains(T,S); its template reworded after the D047 review of "
         "change 6 (a), round 1, D186 #2), which together state the book's statement premise, "
         "so asserts(W,S) goes from the scheme; the book's three consistency questions (3/CQ1-CQ3), about what the "
         "witness said, are about T (the developer's note F10, after Walton, Reed and Macagno 2008, p. 310, and Walton "
         "2008, pp. 56-58); believes(W,S), biased(W) and implausible(S) are unchanged")
_D037 = (_D186 + "D037: will_occur(E) supports may_occur(E) only through a scheme of its own, in the same context, so "
         "that a step from an actual cause meets a modal step when the two are chained; nothing derives "
         "has_occurred from will_occur")
_D038 = (_D186 + "D038: a chain of causal steps backs a consequence scheme's brings_about(A,G) only through an "
         "explicit scheme that keeps the steps' modality and context, a bridge under D075; one application adds one "
         "causal link, and its exception is cause to effect's, interference(E,G) (the developer's note F13, after "
         "Walton, Reed and Macagno 2008, p. 328, and Walton 1995, pp. 140-142)")
_D058 = (_D186 + "D058: the exception compares the precedent case C with the current one, C2, naming both, as D001's "
         "two-case analogy does, with analogy's directional formula difference_against(C,C2,S), where "
         "relevant_differences(R,C) put the rule R where a case belongs; the similarity premise names both cases, "
         "similar_to(C,C2), analogy's predicate, so that C2 is bound in a premise (the developer's note F14, after "
         "Walton 1995, p. 148, and 2005, pp. 84, 144). similar_case/1 and relevant_differences/2 are kept as orphans")
_X1 = (_D186 + "X1, settled by the developer from the literature (D166's practice, 2026-12-24): opposition-normative's "
       "major premise is the conditional of 11.2, cannot_opposite_evaluation(A,X,X2), the upstream's unused predicate "
       "(its template reworded), where it borrowed the descriptive conclusion's cannot_present_sametime with three "
       "places (Walton, Reed and Macagno 2008, pp. 317-318); opposition-descriptive_1 keeps its two places. WAG's "
       "cannot_present_sametime/3, added at the cleaning for the misnamed formula, goes")
_X1B = (_D186 + "X1b, settled with X1: opposition-normative's minor premise is receives_evaluation(A,X), the "
        "antecedent of its major premise, which corrects the book's misprint (W' for W) that the upstream file copied; "
        "as written the scheme argued that A receives X2, so it cannot receive X2")
_X2 = (_D186 + "X2, settled by the developer from the literature (D166's practice, 2026-12-24): illustration's rule "
       "is usually_properties(P1,P2), the generalization over any individual that 6.2's first premise states and "
       "from_example concludes since D014 (Walton, Reed and Macagno 2008, pp. 314-315; Walton 1995, pp. 134-135); X, "
       "in no other formula, goes. usually_properties/3 is kept as an orphan")
_C008 = (_D186 + "D083 (2026-12-13), candidate C008: a domain version of negative_consequences_modal, the possible "
         "harm catastrophic and irreversible, each a premise its arguer supports, reaching the practical conclusion "
         "only by bridge_from_possible_harm; the modal scheme's premises, exceptions and conclusion are kept")
_C013 = (_D186 + "D083 (2026-12-13), candidate C013: a domain version of good_outweighs_bad, its sketch with "
         "brings_about(A,G) added (without it, A's bringing about what G needs does not give G): an answer scheme "
         "for negative consequences' exception good_outweighs(A,B)")
_C0T = "template of candidate C008's sketch (docs/candidates.yml), our own words; " + _D186 + "D083"
_C13T = "template of candidate C013's sketch (docs/candidates.yml), our own words; " + _D186 + "D083"
# Revised on 2026-12-25, after the D047 review of change 6 (a), round 1 (the workspace's
# verify/change6-2026-12-23/d047/read/VERIFY-REVIEW.md; REGISTER-C6's seventh amendment), before the review's round 2:
# two arity faults the developer settled from the literature, as X1 and X2 were, each to be checked in round 2
# (X4, exception_to_rule's inapplicable_rule(R,C2), D186 #3; X5, illustration's valid_rule(P1,P2), D186 #4), and two
# templates reworded (account_contains/2, D186 #2; unconsidered_alternative/2, D186 #7). inapplicable_rule/1 and
# valid_rule/1, the upstream templates whose only use goes, are kept as orphans. Settled again on 2026-12-25 under the
# owner's rule of that day, before round 2's package: X5 concludes valid_rule(P1,P2), since 6.2's conclusion is about the
# rule; X6 binds definition_unfolding's used_in_sense to the thing O; four templates reworded plainly, each argument
# named once (carries_over/2, established_action_warrant/4, unconsidered_alternative/2, valid_rule/2).
_R1 = "the D047 review of change 6 (a), round 1 (2026-12-25), "
_D186R3 = (_D186 + _R1 + "X4 (D186 #3), settled by the developer from the literature as X1 and X2 were, and checked in the "
           "review's round 2: exception_to_rule's exception inapplicable_rule(R) named the rule alone, so that one "
           "argument for it defeated that rule's application to every case; it names the current case, "
           "inapplicable_rule(R,C2), so that it blocks this application of this rule and no other, as D024 scopes the "
           "rule family's exceptions (57/CQ1 asks whether the rule really applies to this case: Walton, Reed and "
           "Macagno 2008, p. 344; Walton 2005, p. 84). inapplicable_rule/1 is kept as an orphan")
_D186R4 = (_D186 + _R1 + "X5 (D186 #4), settled by the developer from the literature as X2 was, and checked in the review's "
           "round 2: illustration concluded valid_rule(Y), which names no rule, so that two illustrations of one "
           "individual by two rules concluded one statement; it concludes valid_rule(P1,P2), that the rule "
           "usually_properties(P1,P2) is valid, as 6.2's conclusion is about the rule, not the case (Walton, Reed and "
           "Macagno 2008, p. 315), so that two rules conclude two statements and two illustrations of one rule support "
           "one; the link to 6.2 is partial, its conclusion restated (links.json). "
           "valid_rule/1 is kept as an orphan")
_D186R2 = ("; reworded after " + _R1 + "D186 #2: the statement premise is that the witness states S as true, as the "
           "book's premise reads (Walton, Reed and Macagno 2008, p. 310), not that the account merely includes S, "
           "which an account that quotes S or floats it as a guess would do")
_D186R7 = ("; reworded after " + _R1 + "D186 #7: the alternative not considered is a further answer to the same "
           "question, which weakens the elimination, not any other possibility; worded more plainly under " + _RULE25)

CHANGE6_D186 = [
    # the templates (in the language's order)
    insert(13, '  acceptance_not_evidence/1: "In this matter, the general acceptance of %s is no evidence that it is true: those who accept it are not placed to know, or the question calls for proof of another kind."', ADD, _D186T + "; " + _D011, scheme="language"),
    insert(13, '  account_contains/2: "In the account %s, the witness states that %s is true."', OWN, _D186T + "; " + _D035 + _D186R2, scheme="language"),
    dict(op="set", line=67,
         before='  cannot_opposite_evaluation/3: "If %s receives the evaluation %s. It cannot receive the opposite evaluation %s at the same time and in the same respect."',
         after='  cannot_opposite_evaluation/3: "If %s is given the evaluation %s, it cannot, in the same respect and at the same time, be given the opposite evaluation %s."',
         category=OWN, reason=_D186T + " (the upstream line reworded, its broken sentence mended); " + _X1, scheme="language"),
    sub(68, '\n  cannot_present_sametime/3: "%s cannot present %s and %s at the same time and in the same respect."', '', OWN, _X1, scheme="language"),
    insert(77, '  catastrophic/1: "%s would be catastrophic."', ADD, _C0T, scheme="language"),
    insert(119, '  doubtful_classification/2: "Classing %s as a kind of %s rests on a definition that is open to doubt here."', OWN, _D186T + "; " + _D032, scheme="language"),
    insert(130, '  exclusive_requirement_alternatives/2: "%s and %s are alternatives that cannot both be required."', OWN, _D186T + "; " + _D017, scheme="language"),
    sub(143, '"%s generally accepted as true."', '"%s is generally accepted as true."', OWN, _D012T, scheme="language"),
    insert(184, '  inapplicable_rule/2: "Rule %s does not apply to the case %s."', OWN, _D186T + "; " + _D186R3, scheme="language"),
    insert(199, '  irreversible/1: "%s could not be undone."', ADD, _C0T, scheme="language"),
    dict(op="set", line=221, before='  more_reliable/0: "There are more reliable account for the sign."',
         after='  more_reliable/2: "The finding %s is more reliably accounted for by something other than %s."',
         category=OWN, reason=_D186T + "; " + _D002, scheme="language"),
    insert(221, '  more_than_coincidence/2: "The correlation between %s and %s is more than a coincidence."', OWN, _D186T + "; " + _D018, scheme="language"),
    insert(227, '  needed_for/2: "%s is needed for %s."', ADD, _C13T, scheme="language"),
    insert(367, '  testifies/2: "%s gave %s as testimony."', OWN, _D186T + "; " + _D035, scheme="language"),
    insert(378, '  unconsidered_alternative/2: "Besides %s and %s there is another answer to the same question that was not considered, so ruling out the first does not establish the second."', OWN, _D186T + "; " + _D015 + _D186R7, scheme="language"),
    insert(380, '  unreliable_in_domain/2: "%s is not a reliable source on %s, however sincere."', OWN, _D186T + "; " + _D010, scheme="language"),
    insert(387, '  valid_rule/2: "The rule that whatever has property %s usually has property %s is valid."', OWN, _D186T + "; " + _D186R4, scheme="language"),
    # popular_opinion (D012, D013; D011 keeps its conclusion)
    sub(416, "- generally_true(A)", "- generally_accepted(A)", OWN, _D012, scheme="popular_opinion"),
    delete(418, "    assumptions:", OWN, _D012, scheme="popular_opinion"),
    delete(419, "      - generally_accepted(A)", OWN, _D012, scheme="popular_opinion"),
    # illustration (X2; X5, D186 #4, the review's round 1)
    sub(606, "[X,Y,P1,P2]", "[Y,P1,P2]", OWN, _X2, scheme="illustration"),
    sub(608, "- valid_rule(Y)", "- valid_rule(P1,P2)", OWN, _D186R4, scheme="illustration"),
    sub(610, "- usually_properties(X,P1,P2)", "- usually_properties(P1,P2)", OWN, _X2, scheme="illustration"),
    # opposition-normative (X1, X1b)
    sub(755, "- cannot_present_sametime(A,X,X2)", "- cannot_opposite_evaluation(A,X,X2)", OWN, _X1, scheme="opposition-normative"),
    sub(756, "- receives_evaluation(A,X2)", "- receives_evaluation(A,X)", OWN, _X1B, scheme="opposition-normative"),
    # alternative_cognitive (D015)
    insert(796, "    exceptions:", OWN, _D015, scheme="alternative_cognitive"),
    insert(796, "      - unconsidered_alternative(A,B)", OWN, _D015, scheme="alternative_cognitive"),
    # alternative_normative (D016, D017)
    sub(806, "- not_required(B)", "- \u00acis_required(B)", OWN, _D017, scheme="alternative_normative"),
    sub(808, "- can_be_required(A,B)", "- exclusive_requirement_alternatives(A,B)", OWN, _D017, scheme="alternative_normative"),
    # sign (D002)
    sub(1171, "- more_reliable", "- more_reliable(A,B)", OWN, _D002, scheme="sign"),
    # correlation_to_cause (D018)
    sub(1762, "- explanatory_theory(E1,E2)", "- more_than_coincidence(E1,E2)", OWN, _D018, scheme="correlation_to_cause"),
    # position_to_know (D010)
    insert(1911, "      - unreliable_in_domain(W,D)", OWN, _D010, scheme="position_to_know"),
    # exception_to_rule, the argument from precedent (D058; X4, D186 #3, the review's round 1)
    sub(1983, "[S,C,R]", "[S,C,C2,R]", OWN, _D058, scheme="exception_to_rule"),
    sub(1986, "- similar_case(C)", "- similar_to(C,C2)", OWN, _D058, scheme="exception_to_rule"),
    sub(1990, "- relevant_differences(R,C)", "- difference_against(C,C2,S)", OWN, _D058, scheme="exception_to_rule"),
    sub(1991, "- inapplicable_rule(R)", "- inapplicable_rule(R,C2)", OWN, _D186R3, scheme="exception_to_rule"),
    # verbal_classification (D032)
    insert(2042, "    exceptions:", OWN, _D032, scheme="verbal_classification"),
    insert(2042, "      - doubtful_classification(F,G)", OWN, _D032, scheme="verbal_classification"),
    # witness_testimony (D034, D035)
    sub(2054, "[W,D,S]", "[W,D,S,T]", OWN, _D035, scheme="witness_testimony"),
    sub(2058, "- in_domain(D,S)", "- in_domain(S,D)", OWN, _D034, scheme="witness_testimony"),
    sub(2060, "- asserts(W,S)", "- testifies(W,T)", OWN, _D035, scheme="witness_testimony"),
    insert(2060, "      - account_contains(T,S)", OWN, _D035, scheme="witness_testimony"),
    sub(2062, "- internally_consistent(S)", "- internally_consistent(T)", OWN, _D035, scheme="witness_testimony"),
    sub(2064, "- inconsistent_with_known_facts(S)", "- inconsistent_with_known_facts(T)", OWN, _D035, scheme="witness_testimony"),
    sub(2065, "- inconsistent_with_other_witnesses(S)", "- inconsistent_with_other_witnesses(T)", OWN, _D035, scheme="witness_testimony"),
]
CHANGE6_D186 += [insert(2068, text, ADD, _D011, scheme='bridge_from_popular_opinion') for text in ['', '  - id: bridge_from_popular_opinion', '    meta:', '      title: From General Acceptance to the Claim (bridge)', '      source: >', "        WAG's bridge (decision D011, with D075; applied by change 6, proposal D186), after Walton 1999, pp.", "        166-167, 224, 236, and Walton 2006, pp. 91-92: an explicit warrant from popular_opinion's conclusion to", '        the claim, with an exception of its own, never counted as evidence beside the reason it bridges. Not in', '        the compendium.', '    variables: [A]', '    conclusions:', '      - A', '    premises:', '      - reason_in_favor(A)', '    exceptions:', '      - acceptance_not_evidence(A)']]
CHANGE6_D186 += [insert(2068, text, ADD, _D037, scheme='predicted_to_possible') for text in ['', '  - id: predicted_to_possible', '    meta:', '      title: From a Predicted Event to a Possible One', '      source: >', "        WAG's scheme (decision D037, 2026-11-22; applied by change 6, proposal D186): an event that will occur", '        may occur, in the same context, so that a causal step from an actual cause (cause_to_effect, which', '        concludes will_occur) meets a modal step (cause_to_effect_modal, from may_occur) when the two are', '        chained (D037, D038). Nothing derives has_occurred from will_occur (D037). Not in the compendium.', '    variables: [E]', '    conclusions:', '      - may_occur(E)', '    premises:', '      - will_occur(E)']]
CHANGE6_D186 += [insert(2068, text, ADD, _D038, scheme='bridge_from_causal_chain') for text in ['', '  - id: bridge_from_causal_chain', '    meta:', '      title: From a Causal Chain to a Consequence (bridge)', '      source: >', "        WAG's bridges (decision D038, under D075; applied by change 6, proposal D186), after 28 (Walton, Reed and", '        Macagno 2008, p. 328; Walton 1995, pp. 140-142): an action that brings about E, and E\'s causing G, back', "        the consequence schemes' premise that the action brings about G, one causal link at a time, with cause to", "        effect's exception interference(E,G). Not in the compendium.", '    variables: [A,E,G]', '    conclusions:', '      - brings_about(A,G)', '    premises:', '      - brings_about(A,E)', '      - causes(E,G)', '    exceptions:', '      - interference(E,G)']]
CHANGE6_D186 += [insert(2068, text, ADD, _D038, scheme='bridge_from_causal_chain_modal') for text in ['', '  - id: bridge_from_causal_chain_modal', '    meta:', '      title: From a Possible Causal Chain to a Possible Consequence (bridge)', '      source: >', "        WAG's bridges (decision D038, under D075; applied by change 6, proposal D186), after 28 (Walton, Reed and", "        Macagno 2008, p. 328; Walton 1995, pp. 140-142): the modal form of bridge_from_causal_chain, from an", "        action that may bring about E, and E's causing G, to may_bring_about(A,G), the premise of the modal", '        consequence schemes (D008). Not in the compendium.', '    variables: [A,E,G]', '    conclusions:', '      - may_bring_about(A,G)', '    premises:', '      - may_bring_about(A,E)', '      - causes(E,G)', '    exceptions:', '      - interference(E,G)']]
CHANGE6_D186 += [insert(2068, text, ADD, _C008, scheme='precaution') for text in ['', '  - id: precaution', '    meta:', '      title: Precaution against a Catastrophic, Irreversible Harm', '      source: >', "        WAG's domain version of negative_consequences_modal (candidate C008, decision D083, 2026-12-13; applied", '        by change 6, proposal D186): the harm the action may bring about would be catastrophic and could not be', '        undone, each a premise its arguer supports. It keeps the modal scheme\'s premises, exceptions and', '        conclusion, so it reaches the practical conclusion only by bridge_from_possible_harm, whose premise asks', '        whether the chance matters to the decision given what the harm would be: a merely conceivable harm is', '        no veto. Not in the compendium.', '    variables: [A,G]', '    conclusions:', '      - may_be_unwise_to_perform(A,G)', '    premises:', '      - may_bring_about(A,G)', '      - bad(G)', '      - catastrophic(G)', '      - irreversible(G)', '    exceptions:', '      - good_outweighs(A,G)', '      - too_slight(A,G)', '      - harm_discounted_by_bearer(A,G)']]
CHANGE6_D186 += [insert(2068, text, ADD, _C013, scheme='greater_good') for text in ['', '  - id: greater_good', '    meta:', '      title: The Greater Good', '      source: >', "        WAG's domain version of good_outweighs_bad (candidate C013, decision D083, 2026-12-13; applied by change", '        6, proposal D186): an answer scheme (D075) that concludes negative consequences\' exception', '        good_outweighs(A,B) from a good G that the action A brings about, that matters more than the harm B,', "        and that cannot be had without B. D083 added brings_about(A,G) to the candidate's sketch: A's bringing", "        about what G needs does not give G. After the side-effects premise of practical reasoning (Walton 1998,", '        The New Dialectic, p. 155). Not in the compendium.', '    variables: [A,B,G]', '    conclusions:', '      - good_outweighs(A,B)', '    premises:', '      - brings_about(A,B)', '      - bad(B)', '      - brings_about(A,G)', '      - needed_for(B,G)', '      - good(G)', '      - matters_more(G,B)']]
_R3T = ("template reworded after the D047 review of change 6 (a), round 3 (VERIFY-REVIEW3.md), settled by the developer under " + _RULE25 + ": ")
CHANGE6_D186 += [
    sub(64, '"Either %s or %s can be the case."', '"Either %s or %s can be the case, and the argument takes these two as the live answers."', OWN, _R3T + "D186 #7: the book's premise (13.1) in its words, with the argument's taking A and B as the live answers, which tells an elimination from a mere list", scheme='alternative_cognitive'),
    sub(188, '"%s is inconsistent with the known facts."', '"%s is inconsistent with what is known in the case from sources other than the witness."', OWN, _R3T + "D186 #12: the limit its question gives the exception, a source other than the witness (Walton, Reed and Macagno 2008, p. 310)", scheme='witness_testimony'),
    sub(190, '"%s is inconsistent with what other witnesses assert."', '"%s is inconsistent with what witnesses who did not confer with the witness assert."', OWN, _R3T + "D186 #12: the limit its question gives the exception, witnesses who did not confer with the witness (Walton, Reed and Macagno 2008, p. 310)", scheme='witness_testimony'),
]

OPS += OWNER_REPAIRS + ADDITIONS + ANALOGY + CONSEQUENCES + D084 + PRACTICAL + CONSEQUENCES_C3 + PRACTICAL_C4 + FINDING_OUT_D095 + CAUSAL_D097 + EXAMPLE_FALSIFICATION_D014_D054 + CATALOGUE_ERRATA_D042_D154 + TITLES_D154 + CHANGE5_D173 + RULES_F20 + CHANGE6_D186

# ----------------------------------------------------------------------
# 2026-12-24: change 6 (a)'s candidate schemes (proposal D188): partial_ground (draft D-02), decided under D047 in
# change 6 (a)'s round, and definition_unfolding (C028) and reductio (C029), which D176 lets enter in D177's design.
# Templates are our own. Revised on 2026-12-25, after the round's first review (the workspace's
# verify/change6-2026-12-23/d047/read/VERIFY-REVIEW.md): track_record (draft D-03), applied here with the three, was
# rejected on its evidence and is removed before the gate kit is built (REGISTER-C6 §2), its scheme and its five
# templates with it (it returns to docs/candidates.yml as C037); partial_ground's three templates are reworded
# (C036-1, C036-2).
_D188 = ("change 6 (a), proposal D188 (the census of 18 December 2026; the proof-family test of 22 December 2026, D176): "
         "a scheme the coders needed, so that a step is coded with it and not with Other")
_D188T = "template for proposal D188's schemes, in our own words"
_D188R = _D188T + ", reworded after the D047 review of change 6 (a), round 1 (2026-12-25), "
_D188X6 = (_D188T + ", bound to the thing after the D047 review of change 6 (a), round 1 (2026-12-25): X6, settled by "
           "the developer under " + _RULE25 + ", and checked in the review's round 2: used_in_sense(G,D) named "
           "neither the thing nor the argument, so a challenge of one use of the term counted against every argument "
           "that used it in that sense; a word's sense is fixed occurrence by occurrence (an equivocation is a word "
           "meant one way in one occurrence and another way in another: Walton 1996, Fallacies Arising from "
           "Ambiguity, pp. 5-6), so used_in_sense(O,G,D) speaks of calling O a G")

CHANGE6_D188 = [
    insert(69, '  carries_over/2: "What argument %s concludes beyond %s is relevantly like what its grounds are about, so they support it too."', ADD,
           _D188R + "C036-1: the exception is the transfer by likeness that its question asks about, where the template stated the result; each argument named once, as Carneades's validator requires, and worded more plainly under " + _RULE25),
    insert(96, '  concludes_beyond/2: "The conclusion of argument %s reaches beyond %s."', ADD,
           _D188R + "C036-2: the conclusion reaches beyond K, where 'claims more than K' presupposed that it contains K, which a ground about an earlier time does not"),
    insert(98, '  contradictory/1: "%s cannot be so: it contradicts itself or what is granted."', ADD, _D188T),
    insert(104, '  covers_only/2: "The grounds of argument %s are about %s alone."', ADD,
           _D188R + "C036-1: 'are about K alone', where 'bear only on K' could be read as having no bearing beyond K, which would deny the exception"),
    insert(111, '  defined_by/2: "%s is defined by the condition %s."', ADD, _D188T),
    insert(141, '  follows_under/2: "On the supposition that %s, it follows that %s."', ADD, _D188T),
    insert(251, '  only_supposition/2: "Getting from %s to %s rests on no other open supposition, only on what is granted."', ADD, _D188T),
    insert(365, '  supposed/1: "Suppose, for the argument, that %s."', ADD, _D188T),
    insert(381, '  used_in_sense/3: "Where %s is said to be an instance of class %s, the class is meant as the definition %s defines it."', ADD, _D188X6),
]
CHANGE6_D188 += [insert(2068, text, ADD, _D188, scheme='partial_ground') for text in ['', '  - id: partial_ground', '    meta:', '      title: Argument from a Ground That Falls Short of Its Conclusion', '      source: >', "        WAG's scheme from draft D-02 (the Other analysis, 16 December 2026; the census of 18 December 2026: four", "        sightings in four discussions; proposal D188, decided under D047 in change 6 (a)'s review, 2026-12-25). An", '        undercutter: the grounds of an argument are about K alone (some of the cases, an earlier time, a condition),', '        and its conclusion reaches beyond K, so the argument as stated does not support its conclusion; that what it', '        concludes beyond K is relevantly like K, so that its grounds support that too, is its exception, the original', "        arguer's to show. The traditional secundum quid, and the converse accident of argument from example (Woods and", '        Walton 1982, pp. 64-66; Walton 1992, pp. 73-75). Not in the compendium.', '    variables: [A,K]', '    conclusions:', '      - undercut(A)', '    premises:', '      - covers_only(A,K)', '      - concludes_beyond(A,K)', '    exceptions:', '      - carries_over(A,K)']]
CHANGE6_D188 += [insert(2068, text, ADD, _D188, scheme='definition_unfolding') for text in ['', '  - id: definition_unfolding', '    meta:', '      title: Unfolding a Definition', '      source: >', "        WAG's scheme from candidate C028 (decision D176, 2026-12-22; proposal D188, change 6 (a)). From a thing's", "        being of a defined kind to its meeting the definition's condition: the converse of", '        definition_to_verbal_classification, and a rule of proof writing (Velleman 2019, p. 105; Cummings 2020, p.', '        37). Among the arguments by rule, a strict child of established_rule (D177): no exception; that the term is', "        meant in the definition's sense where the thing is called by it is an assumption (X6). Not in the compendium.", '    variables: [O,G,D]', '    conclusions:', '      - satisfies_definition(O,D)', '    premises:', '      - instance(O,G)', '      - defined_by(G,D)', '    assumptions:', '      - used_in_sense(O,G,D)']]
CHANGE6_D188 += [insert(2068, text, ADD, _D188, scheme='reductio') for text in ['', '  - id: reductio', '    meta:', '      title: Reductio ad Absurdum', '      source: >', "        WAG's scheme from candidate C029 (decision D176, 2026-12-22; proposal D188, change 6 (a)). A supposition is", '        refuted by an impossibility derived from it with what is granted; listed under deductive reasoning by Walton,', '        Reed and Macagno (2008, p. 349) and Walton (2013, p. 110). Strict (D177): no exception; that the derivation', '        used no other open supposition is an assumption. Not in the compendium.', '    variables: [S,C]', '    conclusions:', '      - ¬S', '    premises:', '      - supposed(S)', '      - follows_under(S,C)', '      - contradictory(C)', '    assumptions:', '      - only_supposition(S,C)']]

OPS += CHANGE6_D188
