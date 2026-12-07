# Problem · Goals · Scope

Status: living · Owner: PM · 2026-12-07

## Problem
Retail bond investors track watchlist vs portfolio, payouts, goals, and ratings across messy sources. Existing UI had duplicate components, overflow, and inconsistent design; data entry was error-prone.

## Goals
- Clean, modern frontend (Stitch-locked designs) for Android Flutter app
- Local-first SQLite backend with reliable ISIN lookup and portfolio tracking
- Contract-first JSON API (loopback) preserving all existing functionality

## Scope IN
- Frontend redesign (locked screens)
- Database design (8 tables) + Liquibase path
- JSON API backend design → implementation
- Scraping/reference data for user-tracked ISINs only

## Scope OUT
- Cloud multi-tenant · GraphQL · export/share surfaces (SEC-P8) · factory reset · Waydroid/old Chaquopy app
