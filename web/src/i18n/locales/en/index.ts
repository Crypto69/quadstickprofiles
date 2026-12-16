/**
 * English, the source language: one file per part of the app, each under its
 * own top-level key (the file name). Imported one by one so the keys are typed:
 * t('nav.profiles') is checked against these files at build time. A new file
 * needs a line here and the same file in every other language.
 */
import about from './about.json'
import app from './app.json'
import badge from './badge.json'
import checklist from './checklist.json'
import common from './common.json'
import console from './console.json'
import device from './device.json'
import drive from './drive.json'
import editor from './editor.json'
import error from './error.json'
import finding from './finding.json'
import findingJoin from './findingJoin.json'
import findings from './findings.json'
import language from './language.json'
import learn from './learn.json'
import led from './led.json'
import library from './library.json'
import nav from './nav.json'
import pad from './pad.json'
import rows from './rows.json'
import settings from './settings.json'
import tester from './tester.json'
import update from './update.json'

export default {
  about,
  app,
  badge,
  checklist,
  common,
  console,
  device,
  drive,
  editor,
  error,
  finding,
  findingJoin,
  findings,
  language,
  learn,
  led,
  library,
  nav,
  pad,
  rows,
  settings,
  tester,
  update,
}
