"""Coerenza tra schemi, istruzioni e configurazione: errori che altrimenti si scoprirebbero solo usando l'app."""
import pytest
from pydantic import ValidationError
from src import prompt
from src.configurazione import DISPOSITIVO_IN_INGLESE, SFORZO
from src.prompt import AnalisiRichiesta, RiepilogoTicket

def test_ogni_dispositivo_ha_descrizione_e_nome_inglese():
    assert set(prompt.DESCRIZIONE_DISPOSITIVI) == set(DISPOSITIVO_IN_INGLESE)

def test_analisi_accetta_solo_valori_previsti():
    valida = dict(richiesta_en="x", dispositivo="POS", marca="non indicata", categoria="Hardware", codice_errore=None)
    AnalisiRichiesta(**valida)
    for campo, valore in [("dispositivo", "stampante"), ("marca", "HP"), ("categoria", "Rete")]:
        with pytest.raises(ValidationError):
            AnalisiRichiesta(**{**valida, campo: valore})

def test_il_ticket_non_chiede_il_dispositivo_all_llm():
    # Il dispositivo lo mette l'app (osservazione 9 del notebook 08): l'LLM non deve poterlo cambiare
    assert "dispositivo" not in RiepilogoTicket.model_fields

def test_regole_aggiunte_dopo_la_valutazione():
    # Notebook 08, sezione 5: se una di queste frasi sparisce per errore, il test lo segnala
    assert "impostazioni di rete o di condivisione di Windows" in prompt.ISTRUZIONI_RISPOSTA
    assert "L'elenco non è completo" in prompt.ISTRUZIONI_RISPOSTA
    assert 'non usare la parola "estratti"' in prompt.ISTRUZIONI_RISPOSTA

def test_istruzioni_senza_parole_vecchie():
    # "brani" è stato sostituito da "estratti" ovunque (notebook 07): un prompt deve usare una parola sola
    for nome in ["ISTRUZIONI_ANALISI", "ISTRUZIONI_HYDE", "ISTRUZIONI_RISPOSTA", "ISTRUZIONI_TICKET"]:
        assert "brani" not in getattr(prompt, nome), nome

def test_le_istruzioni_elencano_tutti_i_dispositivi_e_le_categorie():
    for dispositivo in prompt.DISPOSITIVI:
        assert f"- {dispositivo}:" in prompt.ISTRUZIONI_ANALISI
    for categoria in prompt.CATEGORIE:
        assert f"- {categoria}:" in prompt.ISTRUZIONI_ANALISI and f"- {categoria}:" in prompt.ISTRUZIONI_TICKET

def test_sforzo_definito_per_ogni_compito():
    assert set(SFORZO) == {"analisi", "hyde", "risposta", "ticket"}
    assert set(SFORZO.values()) <= {"none", "low", "medium", "high"}