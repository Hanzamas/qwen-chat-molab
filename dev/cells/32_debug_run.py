mo.stop(not dbg_btn.value)
# the exit code is in the output's title; returned as the cell's value it would replace the output
_code = Sys.run_live(dbg_cmd.value, "Shell", keep=400)
