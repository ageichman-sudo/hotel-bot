# bot/gift/__init__.py
"""Подарочные сертификаты"""
from bot.gift.certificate_generator import CertificateGenerator, generate_code

__all__ = ["CertificateGenerator", "generate_code"]
