import json, subprocess, sys, tempfile, unittest
from unittest.mock import MagicMock, patch
from pathlib import Path
ROOT=Path(__file__).parents[1]
def run(*args): return subprocess.run([sys.executable,"-m","lightburn_earrings.cli",*args],cwd=ROOT,env={"PYTHONPATH":str(ROOT/"src")},capture_output=True,text=True)
class CLITests(unittest.TestCase):
 def test_packaging_includes_two_skills_and_safe_installer_dry_run(self):
  setup=ROOT/".agents/skills/lightburn-earrings-setup/SKILL.md"
  runtime=ROOT/".agents/skills/lightburn-earrings/SKILL.md"
  self.assertTrue(setup.is_file()); self.assertTrue(runtime.is_file())
  installer=(ROOT/"scripts/install-macos.sh").read_text()
  self.assertIn("lightburn-earrings-setup",installer); self.assertIn("--dry-run",installer); self.assertIn("--uninstall",installer)
  self.assertIn('cp -R "$ROOT/.agents/skills/lightburn-earrings"',installer)
  self.assertIn('cp -R "$ROOT/.agents/skills/lightburn-earrings-setup"',installer)
  self.assertTrue((ROOT/".agents/skills/lightburn-earrings-setup/agents/openai.yaml").is_file())
 def test_udp_binds_official_reply_port_and_never_uses_start(self):
  from lightburn_earrings.cli import lightburn_udp
  inbound=MagicMock(); outbound=MagicMock(); inbound.recvfrom.return_value=(b"OK",("127.0.0.1",19840))
  with patch("lightburn_earrings.cli.socket.socket",side_effect=[inbound,outbound]):
   result=lightburn_udp("PING")
  self.assertTrue(result["ok"]); inbound.bind.assert_called_once_with(("127.0.0.1",19841)); outbound.sendto.assert_called_once_with(b"PING",("127.0.0.1",19840))
  with self.assertRaises(ValueError): lightburn_udp("START")
 def test_udp_timeout_and_missing_handoff_file_fail_safely(self):
  from lightburn_earrings.cli import lightburn_udp
  inbound=MagicMock(); outbound=MagicMock(); inbound.recvfrom.side_effect=__import__("socket").timeout
  with patch("lightburn_earrings.cli.socket.socket",side_effect=[inbound,outbound]): self.assertFalse(lightburn_udp("STATUS")["ok"])
  self.assertFalse(lightburn_udp("IMPORT",path="/does/not/exist")["ok"])
 def test_loadfile_timeout_reports_possible_save_modal(self):
  from lightburn_earrings.cli import cmd
  from argparse import Namespace
  with patch("lightburn_earrings.cli.lightburn_udp",return_value={"ok":False,"command":"LOADFILE","reply":None,"error":"timed out waiting for LightBurn UDP response"}):
   result=cmd(Namespace(action="open",host="127.0.0.1",file="design.svg"))
  self.assertTrue(result["dispatched"]); self.assertFalse(result["acknowledged"]); self.assertTrue(result["possible_modal"]); self.assertFalse(result["ok"])
 def test_project_to_native_and_hierarchy(self):
  with tempfile.TemporaryDirectory() as tmp:
   p=Path(tmp)/"a.lbear"; out=Path(tmp)/"a.svg"
   self.assertEqual(run("new",str(p),"--name","Set").returncode,0)
   self.assertEqual(run("add-earring",str(p),"--name","Leaf").returncode,0)
   self.assertEqual(run("add-shape",str(p),"--earring","Leaf","--name","Hole","--kind","circle","--radius","1").returncode,0)
   r=run("list",str(p),"--json"); self.assertEqual(json.loads(r.stdout)[0]["earring"],"Leaf")
   self.assertEqual(run("build",str(p),"--output",str(out)).returncode,0)
   self.assertIn('data-earring="Leaf"',out.read_text())
   self.assertIn('transform="scale(1,-1)"',out.read_text())
   self.assertIn('mm"',out.read_text())
   self.assertIn('viewBox="-1 -1 2 2"',out.read_text())
   import xml.etree.ElementTree as ET; ET.parse(out)
 def test_validation_blocks_bad_native_shape(self):
  with tempfile.TemporaryDirectory() as tmp:
   p=Path(tmp)/"a.lbear"; run("new",str(p),"--name","Set"); run("add-earring",str(p),"--name","Leaf")
   run("add-shape",str(p),"--earring","Leaf","--name","Bad","--kind","circle","--radius","0")
   self.assertEqual(run("build",str(p),"--output",str(Path(tmp)/"x.svg")).returncode,2)
 def test_experimental_native_requires_opt_in_and_validate_is_nonzero(self):
  with tempfile.TemporaryDirectory() as tmp:
   p=Path(tmp)/"a.lbear"; run("new",str(p),"--name","Set"); run("add-earring",str(p),"--name","Leaf")
   run("add-shape",str(p),"--earring","Leaf","--name","Bad","--kind","circle","--radius","0")
   self.assertEqual(run("validate",str(p),"--json").returncode,2)
   self.assertEqual(run("build",str(p),"--format","lbrn2","--output",str(Path(tmp)/"x.lbrn2")).returncode,2)
 def test_edit_delete_and_profiles(self):
  with tempfile.TemporaryDirectory() as tmp:
   tmp=Path(tmp); p=tmp/"a.lbear"; bundle=tmp/"device.lbdev"; bundle.write_text("device")
   run("new",str(p),"--name","Set"); run("add-earring",str(p),"--name","Leaf")
   run("add-shape",str(p),"--earring","Leaf","--name","Hole","--kind","circle","--radius","1")
   self.assertEqual(run("edit-shape",str(p),"--earring","Leaf","--shape","Hole","--name","Hook hole").returncode,0)
   self.assertEqual(run("delete-shape",str(p),"--earring","Leaf","--shape","Hook hole").returncode,0)
   store=tmp/"store"; self.assertEqual(run("profile-add","--store",str(store),str(bundle),"--name","My Device").returncode,0)
   listed=run("profile-list","--store",str(store),"--json"); self.assertEqual(json.loads(listed.stdout)[0]["id"],"my-device")
 def test_polygon_is_editable_and_invalid_polygon_is_blocked(self):
  with tempfile.TemporaryDirectory() as tmp:
   tmp=Path(tmp); p=tmp/"a.lbear"; out=tmp/"triangle.svg"
   run("new",str(p),"--name","Set"); run("add-earring",str(p),"--name","Triangle")
   run("add-shape",str(p),"--earring","Triangle","--name","Cut triangle","--kind","polygon","--points","115,40 123,40 119,48")
   self.assertEqual(run("build",str(p),"--output",str(out)).returncode,0); text=out.read_text()
   self.assertIn('<polygon ',text); self.assertIn('points="115,40 123,40 119,48"',text)
   run("add-shape",str(p),"--earring","Triangle","--name","Bad","--kind","polygon","--points","1,1 2,2")
   self.assertEqual(run("validate",str(p)).returncode,2)
