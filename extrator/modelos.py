"""Formato fixo que a IA precisa devolver, qualquer que seja o layout do PDF.

A IA devolve o preço como TEXTO, igual ao impresso. Quem converte para número
é o código (regras.py). Assim dá para procurar o texto de volta no PDF.
"""
from typing import Literal, Optional

from pydantic import BaseModel, ConfigDict, Field


class Base(BaseModel):
    model_config = ConfigDict(extra="forbid")


class Preco(Base):
    acabamento: str = Field(description="Grade de tecido, madeira, pedra ou cor, como impresso, sem asterisco. Ex.: 'Grade 1', 'Couro', 'Freijó'")
    situacao: Literal["preco", "sob_consulta", "nao_disponivel"] = Field(description="'nao_disponivel' quando a célula tem traço ou está vazia")
    impresso: Optional[str] = Field(description="Preço que vale hoje, copiado exatamente como impresso, sem 'R$'. Ex.: '1.389,00', '2.350'. Nulo se não houver preço")
    riscado: Optional[str] = Field(description="Preço antigo riscado ao lado, copiado como impresso, ou nulo")
    promocao_ate: Optional[str] = Field(description="Data final da promoção em AAAA-MM-DD, ou nulo")


class Produto(Base):
    codigo: str
    produto: str = Field(description="Nome do produto. Se a célula estiver vazia porque o nome só aparece na primeira linha do grupo, repita o nome, inclusive quando o grupo continua em outra página")
    categoria: str = Field(description="Título da seção, sem '(continuação)'")
    configuracao: Optional[str] = Field(description="O que diferencia este código dentro do produto, como impresso (ex.: '3 lugares', 'Assento a 65 cm (balcão)'). Nulo se não houver")
    medidas: Optional[str] = Field(description="Medidas como impressas, sem a unidade")
    pagina: int
    precos: list[Preco]


class Correcao(Base):
    codigo: str
    acabamento: Optional[str] = Field(description="Mesmo nome de acabamento usado na lista de produtos")
    tipo: Literal["preco_corrigido", "fim_de_linha", "preco_futuro", "outro"]
    valor: Optional[str] = Field(description="Preço citado na correção, copiado como impresso, sem 'R$', ou nulo")
    data: Optional[str] = Field(description="Data citada, em AAAA-MM-DD, ou nulo")
    texto: str = Field(description="Frase completa da correção, como impressa")
    pagina: int


class Condicao(Base):
    tema: str = Field(description="Uma ou duas palavras. Ex.: 'IPI', 'Frete', 'Pagamento'")
    texto: str
    pagina: int


class Tabela(Base):
    fornecedor: str
    numero: Optional[str]
    vigencia_inicio: Optional[str] = Field(description="AAAA-MM-DD")
    substitui: Optional[str]
    total_paginas: int
    grades: list[str] = Field(description="Grades de tecido da mais barata para a mais cara, na ordem impressa. Vazio se não houver")
    condicoes: list[Condicao]
    produtos: list[Produto]
    correcoes: list[Correcao]
