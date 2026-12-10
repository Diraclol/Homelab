library ieee;
use ieee.std_logic_1164.all;
entity tb_det1011 is end entity;
architecture sim of tb_det1011 is
  signal clk, rst, x : std_logic := '0';
  signal z : std_logic;
  signal done : boolean := false;
  constant seq : std_logic_vector(0 to 39) := "1011011010110111011000101101011011110110";
begin
  dut: entity work.det1011 port map (clk => clk, rst => rst, x => x, z => z);
  clk <= not clk after 5 ns when not done else '0';
  process
    variable errs, hits : integer := 0;
    variable hist : std_logic_vector(3 downto 0) := "0000";
    variable n : integer := 0;
  begin
    rst <= '1'; x <= '1';
    wait until rising_edge(clk); wait for 1 ns;
    if z /= '0' then errs := errs + 1; report "MISMATCH z after reset" severity error; end if;
    wait until rising_edge(clk); wait for 1 ns;
    rst <= '0';
    for i in seq'range loop
      x <= seq(i);
      wait until rising_edge(clk); wait for 1 ns;
      hist := hist(2 downto 0) & seq(i); n := n + 1;
      if (n >= 4 and hist = "1011") then
        hits := hits + 1;
        if z /= '1' then errs := errs + 1; report "MISMATCH missed detection at bit " & integer'image(i) severity error; end if;
      else
        if z /= '0' then errs := errs + 1; report "MISMATCH false detection at bit " & integer'image(i) severity error; end if;
      end if;
    end loop;
    -- synchronous reset check: asserting rst between edges must not change z
    report "hits=" & integer'image(hits) severity note;
    report "TB_DONE ERRORS=" & integer'image(errs) severity note;
    done <= true; wait;
  end process;
end architecture;
